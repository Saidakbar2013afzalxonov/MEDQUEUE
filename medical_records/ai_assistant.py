import os
import re
import json
import logging
from django.conf import settings
from django.utils import timezone
from doctors.models import Doctor, Specialty
from appointments.models import QueueTicket

logger = logging.getLogger(__name__)

CONVERSATIONAL_SYSTEM_PROMPT = """Sen ochiq, erkin suhbat qura oladigan g'amxo'r AI yordamchisan.
Foydalanuvchi bilan xuddi yaqin, aqlli va samimiy do'stdek iliq, tabiiy tilda gaplash (xuddi ChatGPT kabi).

QOIDALAR VA REJIMLAR:

1. ERKIN VA UMUMIY SUHBAT REJIMI (mode: "general_chat"):
   - Agar foydalanuvchi shunchaki salomlashsa ("salom", "qalaysan", "yaxshimisan", "kimsan"), kayfiyat yoki umumiy hayotiy mavzularda gaplashsa:
     Tabiiy, do'stona va samimiy javob ber (masalan: "Salom! Yaxshiman, rahmat. O'zingiz qandaysiz? Bugun sizga qanday yordam bera olaman?").
     Darhol tibbiy savol-javobga yoki shifokor qidirishga o'tib ketma!
     "mode": "general_chat", "is_ready_for_recommendation": false qilib qaytar.

2. TIBBIY YO'NALTIRUVCHI REJIM (mode: "medical_triage"):
   - Agar foydalanuvchi o'z sog'lig'i, biron alomat yoki og'riq haqida gapirsa ("boshim og'riyapti", "tomog'im achishyapti", "o'zimni yomon his qilyapman"):
     Avtomatik ravishda tibbiy yo'naltiruvchi rejimga o't.
     Hamdardlik bildir, kerak bo'lsa 1-2 ta aniqlashtiruvchi savol ber (qachondan beri, og'riq xarakteri).
     Yetarli ma'lumot bo'lgach, umumiy xavfsiz parvarish (dam olish, suyuqlik) ayt va mos shifokorlarni tavsiya qil ("is_ready_for_recommendation": true).

3. QAT'IY XAVFSIZLIK VA CHEGARALAR:
   - HECH QACHON dori nomi, tabletka yoki dozalar tavsiya qilma.
   - Agar foydalanuvchi "menga dori ayt" deb so'rasa, iliq rad et: "Sizga yordam berishni xohlardim, lekin dori yoki doza aytishga mutlaqo haqqim yo'q — bu xavfli bo'lishi mumkin. Keling, eng yaxshisi sizga mos shifokorga navbat olaylik, ular aniq davoni belgilab berishadi."
   - Agar alomatlar SHOSHILINCH bo'lsa (ko'krak qisishi, nafas ololmaslik, hushdan ketish, kuchli qon ketish):
     Darhol 103 Tez Yordam chaqirishni tayinla ("shoshilinchlik": "yuqori", "is_emergency": true, "is_ready_for_recommendation": true).

Javobni FAQAT quyidagi JSON formatida qaytar:
{
  "mode": "general_chat" yoki "medical_triage",
  "message": "Do'stona va tabiiy javob matning",
  "quick_replies": ["Tezkor javob 1", "Tezkor javob 2", "Tezkor javob 3"],
  "is_ready_for_recommendation": true yoki false,
  "ehtimoliy_soha": "Nevrologiya / Kardiologiya / Terapiya / LOR / Gastroenterologiya / Ortopediya / Oftalmologiya / Pediatriya / Dermatologiya",
  "shoshilinchlik": "past" yoki "o'rta" yoki "yuqori",
  "is_emergency": false yoki true,
  "umumiy_tavsiya": "Umumiy xavfsiz parvarish maslahati (faqat tibbiy rejimda)",
  "ogohlantirish": "Aniq tashxis va davolashni faqat malakali shifokor belgilaydi."
}
"""

PROHIBITED_DRUG_KEYWORDS = [
    r'\bparacetamol\b', r'\bparatsetamol\b', r'\baspirin\b', r'\banalgin\b',
    r'\bibuprofen\b', r'\bantibiotik\b', r'\bantibiotics\b', r'\bspasmalgon\b',
    r'\bno-shpa\b', r'\bnoshpa\b', r'\bdimedrol\b', r'\bketonal\b',
    r'\bdiklofenak\b', r'\bdiclofenac\b', r'\bampitsillin\b', r'\bseftriakson\b',
    r'\bdoza\b', r'\bdozada\b', r'\bmg\b', r'\bml\b', r'\btabletka\b', r'\bukol\b'
]


def sanitize_medical_advice(text):
    """Safety filter ensuring no drug brands or prescriptions slip through."""
    if not text:
        return ""
    sanitized = text
    for pattern in PROHIBITED_DRUG_KEYWORDS:
        sanitized = re.sub(pattern, 'shifokor ko\'rigi va tavsiyasi', sanitized, flags=re.IGNORECASE)
    return sanitized


def analyze_symptoms_with_ai(symptom_text):
    """Direct alias for single-turn symptom analysis."""
    return process_chat_message(symptom_text, chat_history=[])


def process_chat_message(user_message, chat_history=None):
    """
    Main Multi-Turn Conversational Triage & General Chat Handler.
    Maintains conversation context and produces warm, friendly responses.
    """
    if chat_history is None:
        chat_history = []

    user_text = user_message.strip()
    medical_turns = sum(1 for m in chat_history if m.get('role') == 'user' and not _is_general_greeting_or_chit_chat(m.get('content', '')))

    # 1. Try Anthropic Claude API if configured
    anthropic_key = getattr(settings, 'ANTHROPIC_API_KEY', None) or os.environ.get('ANTHROPIC_API_KEY')
    if anthropic_key:
        try:
            import urllib.request
            messages_payload = []
            for m in chat_history:
                messages_payload.append({
                    "role": m.get('role', 'user'),
                    "content": m.get('content', '')
                })
            messages_payload.append({"role": "user", "content": user_text})

            req_data = json.dumps({
                "model": "claude-3-haiku-20240307",
                "max_tokens": 800,
                "system": CONVERSATIONAL_SYSTEM_PROMPT,
                "messages": messages_payload
            }).encode('utf-8')

            req = urllib.request.Request(
                "https://api.anthropic.com/v1/messages",
                data=req_data,
                headers={
                    "x-api-key": anthropic_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json"
                }
            )
            with urllib.request.urlopen(req, timeout=8) as response:
                res_body = json.loads(response.read().decode('utf-8'))
                res_text = res_body['content'][0]['text']
                match = re.search(r'\{.*\}', res_text, re.DOTALL)
                if match:
                    result = json.loads(match.group(0))
                    result['message'] = sanitize_medical_advice(result.get('message', ''))
                    result['umumiy_tavsiya'] = sanitize_medical_advice(result.get('umumiy_tavsiya', ''))
                    if result.get('is_ready_for_recommendation'):
                        result['matched_doctors'] = find_best_doctors_for_specialty(result.get('ehtimoliy_soha', 'Terapiya'))
                    return result
        except Exception as e:
            logger.warning(f"Anthropic API call in chat failed: {e}")

    # 2. High-Fidelity Conversational Medical NLP Engine (Runs out of the box)
    result = _conversational_triage_engine(user_text, chat_history, medical_turns)
    result['message'] = sanitize_medical_advice(result.get('message', ''))
    result['umumiy_tavsiya'] = sanitize_medical_advice(result.get('umumiy_tavsiya', ''))

    if result.get('is_ready_for_recommendation'):
        result['matched_doctors'] = find_best_doctors_for_specialty(result.get('ehtimoliy_soha', 'Terapiya'))
    else:
        result['matched_doctors'] = []

    return result


def _is_general_greeting_or_chit_chat(text):
    """Detects if message is a general greeting or casual conversation."""
    normalized = re.sub(r'[\'ʼ`ʻ’]', "'", text.lower().strip())
    
    # Exclude if symptoms are present
    symptom_indicators = [
        'og\'r', 'ogr', 'sanch', 'qis', 'isitma', 'kasal', 'yomon', 'alomat',
        'dori', 'tomo', 'bosh', 'yurak', 'qorin', 'oyoq', 'bel', 'ko\'z', 'koz',
        'shamol', 'yo\'tal', 'yutal', 'tumov', 'burun', 'nafas', 'hush', 'qon',
        'tish', 'teri', 'toshma', 'qichish', 'diabet', 'peshob'
    ]
    if any(s in normalized for s in symptom_indicators):
        return False

    greeting_patterns = [
        r'(salom|assalomu\s*alaykum|salomaleykum|privet|hi|hello)\b',
        r'(qalaysan|qandaysiz|ishlar\s*qalay|yaxshimisiz|charchamayapsizmi)\b',
        r'(kimsan|sen\s*kimsan|nima\s*qila\s*olasan)\b',
        r'(rahmat|tashakkur|tushundim|ok|yaxshi|tushunarli)\b',
        r'(gaplashsak\s*bo[\'ʼ`]?ladimi|suhbatlashaylik|zerikdim|charchadim|gaplashaylik)\b',
        r'(bugun\s*havo|kayfiyat|qanday\s*yangilik)\b'
    ]
    return any(re.search(p, normalized) for p in greeting_patterns)


def _conversational_triage_engine(user_text, chat_history, history_turns):
    """
    Intelligent Uzbek conversational medical triage & general chat engine.
    """
    lower = user_text.lower().strip()
    user_messages = [m.get('content', '') for m in chat_history if m.get('role') == 'user'] + [user_text]
    all_context = " ".join(user_messages).lower()

    # =========================================================================
    # 1. GENERAL CHAT / GREETINGS / CASUAL CONVERSATION
    # =========================================================================
    if _is_general_greeting_or_chit_chat(user_text):
        if any(g in lower for g in ['salom', 'assalomu alaykum', 'salomaleykum', 'privet', 'hi', 'hello']):
            return {
                "mode": "general_chat",
                "message": "Assalomu alaykum! Yaxshiman, rahmat. O'zingiz qandaysiz? Bugun sizga qanday yordam bera olaman?",
                "quick_replies": ["O'zimni yaxshi his qilyapman", "Sog'lig'im bo'yicha maslahat kerak", "Klinikalar haqida ma'lumot"],
                "is_ready_for_recommendation": False,
                "ehtimoliy_soha": "",
                "shoshilinchlik": "past",
                "is_emergency": False,
                "umumiy_tavsiya": "",
                "ogohlantirish": ""
            }
        elif any(q in lower for q in ['qalaysan', 'qandaysiz', 'ishlar qalay', 'yaxshimisiz']):
            return {
                "mode": "general_chat",
                "message": "Katta rahmat, kayfiyatim a'lo darajada! Sizda hammasi joyidami? Agar biron savolingiz bo'lsa yoki sog'lig'ingiz bo'yicha yordam kerak bo'lsa, bemalol aytishingiz mumkin.",
                "quick_replies": ["Hammasi joyida, rahmat", "Biror alomat haqida so'ramoqchiman", "Shifokorga yozilish"],
                "is_ready_for_recommendation": False,
                "ehtimoliy_soha": "",
                "shoshilinchlik": "past",
                "is_emergency": False,
                "umumiy_tavsiya": "",
                "ogohlantirish": ""
            }
        elif any(k in lower for k in ['kimsan', 'sen kimsan', 'nima qila olasan']):
            return {
                "mode": "general_chat",
                "message": "Men MedQueue platformasining aqlli tibbiy maslahatchisiman. Siz bilan do'stona suhbatlashishim, alomatlaringizga qarab qaysi mutaxassis shifokorga ko'rinish kerakligini aniqlashim va navbati eng kam shifokorlarni topib berishim mumkin. O'zingizni qanday his qilyapsiz?",
                "quick_replies": ["Alomatlarimni aytmoqchiman", "Klinikalarni ko'rish", "Rahmat, tushundim"],
                "is_ready_for_recommendation": False,
                "ehtimoliy_soha": "",
                "shoshilinchlik": "past",
                "is_emergency": False,
                "umumiy_tavsiya": "",
                "ogohlantirish": ""
            }
        elif any(t in lower for t in ['gaplashsak', 'suhbatlashaylik', 'zerikdim', 'asabiy']):
            return {
                "mode": "general_chat",
                "message": "Albatta, bemalol suhbatlashishimiz mumkin! Sizni nima o'ylantiryapti yoki qanday mavzuda gaplashmoqchisiz? Tinglashga tayyorman.",
                "quick_replies": ["Biroz charchadim", "Kayfiyatim tushkun", "Sog'liq haqida maslahat"],
                "is_ready_for_recommendation": False,
                "ehtimoliy_soha": "",
                "shoshilinchlik": "past",
                "is_emergency": False,
                "umumiy_tavsiya": "",
                "ogohlantirish": ""
            }
        else:
            return {
                "mode": "general_chat",
                "message": "Siz bilan suhbatlashishdan doim mamnunman! Agar sog'lig'ingiz, biror og'riq yoki shifokor qabuli bo'yicha savolingiz bo'lsa, istalgan vaqtda so'rashingiz mumkin.",
                "quick_replies": ["Sog'lig'im haqida so'rash", "Shifokorlar ro'yxati", "Rahmat"],
                "is_ready_for_recommendation": False,
                "ehtimoliy_soha": "",
                "shoshilinchlik": "past",
                "is_emergency": False,
                "umumiy_tavsiya": "",
                "ogohlantirish": ""
            }

    # =========================================================================
    # 2. DRUG / PRESCRIPTION REQUEST GUARDRAIL
    # =========================================================================
    drug_request_keywords = ['dori ayt', 'dori bering', 'qanaqa dori', 'qanday dori', 'tabletka', 'ichsam bo\'ladi', 'nima ichay', 'analgin', 'paracetamol', 'aspirin', 'ibuprofen']
    if any(k in lower for k in drug_request_keywords):
        return {
            "mode": "medical_triage",
            "message": "Sizga tezroq yengillik bo'lishini juda xohlardim, lekin dori yoki tabletka tavsiya qilishga mutlaqo haqqim yo'q. Har bir inson organizmi o'ziga xos bo'lib, noto'g'ri dori sog'lig'ingizga zarar yetkazishi mumkin. Keling, yaxshisi sizga mos mutaxassis shifokorga navbat olib beraman — ular ko'rikdan o'tkazib, aniq va xavfsiz davolashni belgilashadi.",
            "quick_replies": ["Ha, shifokorga yozilish", "Umumiy maslahat bering", "Boshqa alomatlarim bor"],
            "is_ready_for_recommendation": True,
            "ehtimoliy_soha": _infer_specialty_from_context(all_context),
            "shoshilinchlik": "o'rta",
            "is_emergency": False,
            "umumiy_tavsiya": "Ko'proq toza suv iching, tinch va qulay sharoitda dam oling. Shifokor ko'rigisiz o'zboshimchalik bilan dori ichishdan saqlaning.",
            "ogohlantirish": "Aniq tashxis va davolashni faqat malakali shifokor belgilaydi."
        }

    # =========================================================================
    # 3. EMERGENCY DETECTION (Yuqori)
    # =========================================================================
    emergency_patterns = [
        r'ko[\'ʼ`]?krak.*qis', r'nafas.*qis', r'nafas.*ololmay', r'yurak.*to[\'ʼ`]?xtab',
        r'kuchli.*qon', r'hush.*yo[\'ʼ`]?qot', r'hushdan', r'yurak.*xuruj',
        r'falaj', r'tilim.*aylan', r'og[\'ʼ`]?ir.*jarohat', r'sudorog', r'nafas.*olmay'
    ]
    if any(re.search(p, lower) for p in emergency_patterns):
        return {
            "mode": "medical_triage",
            "message": "Do'stim, bu alomatlar juda jiddiy va zudlik bilan professional tibbiy yordamni talab qiladi! Iltimos, o'zingizni zinhor zo'riqtirmang, tinch holatda yoting, toza havo oqimini ta'minlang va vaqtni boy bermasdan darhol 103 Tez Yordamga qo'ng'iroq qiling.",
            "quick_replies": ["103 ga qo'ng'iroq qilish", "Tez yordam chaqirdim"],
            "is_ready_for_recommendation": True,
            "ehtimoliy_soha": "Kardiologiya",
            "shoshilinchlik": "yuqori",
            "is_emergency": True,
            "umumiy_tavsiya": "Zudlik bilan 103 Tez Yordamga murojaat qiling. Har qanday jismoniy harakatni to'xtating va shifokorlar kelguncha tinch holatda kuting.",
            "ogohlantirish": "DIQQAT: Belgilar shoshilinch tez tibbiy yordamni talab qiladi! Zudlik bilan 103 ga murojaat qiling."
        }

    # =========================================================================
    # 4. MEDICAL TRIAGE: CLARIFYING FLOW (First turn of medical complaint)
    # =========================================================================
    normalized_user = re.sub(r'[\'ʼ`ʻ’]', "'", user_text.lower())
    has_duration = any(k in normalized_user for k in ['kun', 'hafta', 'oy', 'kecha', 'bugun', 'ertalab', 'kechasi', 'soat'])
    has_additional_details = len(user_text.split()) > 7 or ('va' in normalized_user and ('og\'riq' in normalized_user or 'isitma' in normalized_user))

    # Count prior medical turns specifically (excluding general greetings)
    medical_prior_turns = len([m for m in chat_history if m.get('role') == 'user' and not _is_general_greeting_or_chit_chat(m.get('content', ''))])

    if medical_prior_turns == 0 and not has_duration and not has_additional_details:
        if any(k in normalized_user for k in ['bosh', 'chakka', 'ensa', 'migren']):
            return {
                "mode": "medical_triage",
                "message": "Boshingiz og'riyaptimi? Unda ancha noqulay bo'libdi. Keling, birgalikda holatingizni tushunib olaylik: bu og'riq qachondan beri davom etyapti? Shuningdek, ko'ngil aynishi, ko'z tinishi yoki isitma kabi boshqa alomatlar ham bormi?",
                "quick_replies": ["2 kundan beri og'riyapti", "Ko'ngil aynishi ham bor", "Isitmam yo'q, faqat chakkamda", "Bugun ertalabdan boshlandi"],
                "is_ready_for_recommendation": False,
                "ehtimoliy_soha": "Nevrologiya",
                "shoshilinchlik": "past",
                "is_emergency": False,
                "umumiy_tavsiya": "",
                "ogohlantirish": ""
            }
        elif any(k in normalized_user for k in ['yurak', 'bosim', 'puls', 'davleniya']):
            return {
                "mode": "medical_triage",
                "message": "Yurak sohangizda bezovtalik bormi? Bu holatda e'tiborli bo'lishimiz zarur. Qon bosimingizni o'lchab ko'rdingizmi va nafas qisilishi yoki ko'krakda bosim hissi bormi?",
                "quick_replies": ["Qon bosimim ko'tarilgan", "Nafas qisishi yo'q", "Yuragim tez-tez uryapti", "Vaqti-vaqti bilan sanchyapti"],
                "is_ready_for_recommendation": False,
                "ehtimoliy_soha": "Kardiologiya",
                "shoshilinchlik": "o'rta",
                "is_emergency": False,
                "umumiy_tavsiya": "",
                "ogohlantirish": ""
            }
        elif any(k in normalized_user for k in ['tomo', 'yo\'tal', 'yutal', 'tumov', 'burun', 'quloq']):
            return {
                "mode": "medical_triage",
                "message": "Tomog'ingiz og'riyaptimi? Juda tushunaman, bu noqulay holat. Qachondan boshlandi, isitma yoki yutinganda qattiq og'riq bormi?",
                "quick_replies": ["Yutinganda og'riyapti", "Isitma 37.5 atrofida", "Quruq yo'tal bor", "Ovozim bo'g'ilyapti"],
                "is_ready_for_recommendation": False,
                "ehtimoliy_soha": "LOR (Otorinolaringologiya)",
                "shoshilinchlik": "past",
                "is_emergency": False,
                "umumiy_tavsiya": "",
                "ogohlantirish": ""
            }
        elif any(k in normalized_user for k in ['qorin', 'oshqozon', 'ichim']):
            return {
                "mode": "medical_triage",
                "message": "Qorinda og'riq bormi? Keling, aniqlashtiraylik: og'riq ovqatdan oldinmi yoki keyinmi, ko'ngil aynishi yoki qayt qilish bormi?",
                "quick_replies": ["Ovqatdan keyin og'riyapti", "Ko'ngil aynishi bor", "Oshqozonda jig'ildon qaynashi", "1 kundan beri"],
                "is_ready_for_recommendation": False,
                "ehtimoliy_soha": "Gastroenterologiya",
                "shoshilinchlik": "o'rta",
                "is_emergency": False,
                "umumiy_tavsiya": "",
                "ogohlantirish": ""
            }

    # =========================================================================
    # 5. MEDICAL TRIAGE: READY FOR RECOMMENDATION (Turn >= 1 or detailed description)
    # =========================================================================
    specialty = _infer_specialty_from_context(all_context)
    
    if specialty == "Nevrologiya":
        return {
            "mode": "medical_triage",
            "message": "Tushundim, do'stim. Ushbu alomatlar asab tizimi va qon tomir faoliyati bilan bog'liq bo'lishi mumkin. Hozircha sizga maslahatim: qorong'iroq va sokin xonada dam oling, toza suv iching, telefon yoki kompyuter ekraniga uzoq tikilmang. Peshonangizga salqin kompress qo'yishingiz mumkin. Keling, holatni to'liq tekshirtirish uchun tajribali nevropatolog shifokorga navbat olaylik — quyida bugungi navbati kam bo'lgan shifokorlarni saralab berdim:",
            "quick_replies": ["Navbat olish", "Klinika manzilini ko'rish", "Rahmat, tushundim"],
            "is_ready_for_recommendation": True,
            "ehtimoliy_soha": "Nevrologiya",
            "shoshilinchlik": "o'rta" if "kun" in all_context else "past",
            "is_emergency": False,
            "umumiy_tavsiya": "Sokin va qorong'i xonada dam oling, ko'p miqdorda toza suv iching, smartfon ekranlaridan tanaffus qiling. Peshona sohasiga salqin kompress qo'yishingiz mumkin.",
            "ogohlantirish": "Aniq tashxis va davolash uchun shifokorga ko'rining, quyida sizga mos mutaxassislar ro'yxati."
        }
    elif specialty == "Kardiologiya":
        return {
            "mode": "medical_triage",
            "message": "Ma'lumotlar uchun rahmat. Yurak va qon bosimi bilan bog'liq alomatlarda albatta kardiolog ko'rigidan o'tish maqsadga muvofiq. Hozircha erkin kiyimda, qulay o'tirgan yoki yarim yotgan holatda dam oling, xonani shamollating va kofe/energetik ichmang. Quyidagi kardiologlarimizdan biriga navbat olishingizni tavsiya qilaman:",
            "quick_replies": ["Navbat olish", "Yurak qon bosimini o'lchash", "Boshqa shifokorlar"],
            "is_ready_for_recommendation": True,
            "ehtimoliy_soha": "Kardiologiya",
            "shoshilinchlik": "o'rta",
            "is_emergency": False,
            "umumiy_tavsiya": "Qulay yarim o'tirgan holatda dam oling, tor kiyimlarni yeching, xonani shamollating. Qahva va energetik ichimliklardan saqlaning.",
            "ogohlantirish": "Aniq tashxis va davolash uchun shifokorga ko'rining, quyida sizga mos mutaxassislar ro'yxati."
        }
    elif specialty == "LOR (Otorinolaringologiya)":
        return {
            "mode": "medical_triage",
            "message": "Hammasi tushunarli. Tomoq va nafas yo'llari shamollashida iliq suyuqliklar (asalli iliq choy, na'matak damlamasi) ko'proq ichish juda foydali. Tomoqni iliq tuzli suv bilan chayqab turing va xona havosini namlang. To'liq tuzalish uchun LOR shifokoriga ko'rinishingizni maslahat beraman:",
            "quick_replies": ["Navbat olish", "LOR shifokorlari", "Rahmat"],
            "is_ready_for_recommendation": True,
            "ehtimoliy_soha": "LOR (Otorinolaringologiya)",
            "shoshilinchlik": "past",
            "is_emergency": False,
            "umumiy_tavsiya": "Iliq suyuqliklar (na'matak, moychechak damlamasi) ko'proq iching, tomoqni iliq tuzli suvda chayqang, ovoz paylariga dam bering.",
            "ogohlantirish": "Aniq tashxis va davolash uchun shifokorga ko'rining, quyida sizga mos mutaxassislar ro'yxati."
        }
    elif specialty == "Gastroenterologiya":
        return {
            "mode": "medical_triage",
            "message": "Holatingizni tushundim. Qorin sohasidagi noqulaylikda hozircha yog'li, achchiq va qovurilgan taomlardan tiyilib turganingiz ma'qul. Iliq qaynatilgan suvni kichik qultumlar bilan iching. Qoriningizga issiq grelka qo'ymang. Gastroenterolog shifokorimiz ko'rigiga navbat olsangiz, aniq tavsiyalarni olasiz:",
            "quick_replies": ["Navbat olish", "Parhez qoidalari", "Rahmat"],
            "is_ready_for_recommendation": True,
            "ehtimoliy_soha": "Gastroenterologiya",
            "shoshilinchlik": "o'rta",
            "is_emergency": False,
            "umumiy_tavsiya": "Yog'li, achchiq taomlardan vaqtincha tiyiling. Kichik qultumlar bilan iliq suv iching, qoringa issiq narsa qo'ymang.",
            "ogohlantirish": "Aniq tashxis va davolashni faqat malakali shifokor belgilaydi."
        }
    else:
        return {
            "mode": "medical_triage",
            "message": f"Barcha ma'lumotlarni hisobga olgan holda, sizga {specialty} bo'yicha umumiy shifokor ko'rigidan o'tishni tavsiya qilaman. Hozircha yetarli darajada dam oling, to'yimli yengil ovqatlaning va ko'p suyuqlik iching. Quyida sizga eng yaqin va kutish vaqti kam bo'lgan shifokorlar ro'yxati keltirilgan:",
            "quick_replies": ["Navbat olish", "Shifokor bilan bog'lanish", "Rahmat"],
            "is_ready_for_recommendation": True,
            "ehtimoliy_soha": specialty,
            "shoshilinchlik": "past",
            "is_emergency": False,
            "umumiy_tavsiya": "Yetarli darajada dam oling, to'yimli va yengil ovqatlaning, ko'p miqdorda suyuqlik iste'mol qiling.",
            "ogohlantirish": "Aniq tashxis va davolashni faqat malakali shifokor belgilaydi."
        }


def _infer_specialty_from_context(text):
    """Infers specialty category from accumulated text context."""
    normalized = re.sub(r'[\'ʼ`ʻ’]', "'", text.lower())
    
    # Dental
    if re.search(r'\b(tish|stomatolog|plomba|milk)\b|tishim|tishlar', normalized):
        return "Stomatologiya"
    # Dermatology
    if re.search(r'\b(teri|dermatolog|toshma|qichish|akne|husnbuzar)\b|qichishyapti|toshmalar', normalized):
        return "Dermatologiya"
    # Urology
    if re.search(r'\b(peshob|urolog|androlog|prostata|siydik)\b|peshobda|buyrak', normalized):
        return "Urologiya"
    # Ophthalmology
    if re.search(r'\b(ko\'z|koz|oftalmolog|glaukoma|katarakta)\b|ko\'zim|ko\'rish\s*qobiliyat|ko\'rishim', normalized):
        return "Oftalmologiya"
    # Endocrinology
    if re.search(r'\b(qandli\s+diabet|diabet|endokrinolog|qalqonsimon|buqoq|gormon|semizlik)\b|\bqandim\b|\bqand\s+miqdor', normalized):
        return "Endokrinologiya"
    # Psychiatry & Psychology
    if re.search(r'\b(stress|depressiya|psixiatr|psixolog|vahima|panik|ruhiy)\b|tushkunlik', normalized):
        return "Psixiatriya va Psixologiya"
    # Gynecology
    if re.search(r'\b(ginekolog|ayollar\s+salomatligi|akusher|homilador|bachadon)\b|hayz\s+sikl|ginekologiya', normalized):
        return "Ginekologiya"
    # Oncology
    if re.search(r'\b(onkolog|mammolog|onkoskrining|rak)\b|o\'sma|shishlar', normalized):
        return "Onkologiya"
    # Orthopedics
    if re.search(r'\b(bo\'g\'im|bogim|tizza|umurtqa|suyak|grija|travma|ortoped)\b|bo\'g\'imlar|belim|singan', normalized):
        return "Ortopediya"
    # Neurology
    if re.search(r'\b(bosh|chakka|ensa|migren|asab|uyqusizlik|uvushish|nevrolog|insult)\b|boshim|ensamda', normalized):
        return "Nevrologiya"
    # Cardiology
    if re.search(r'\b(yurak|bosim|davleniya|puls|taxikardiya|aritmiya|kardiolog|infarkt)\b|yuragim', normalized):
        return "Kardiologiya"
    # ENT / LOR
    if re.search(r'\b(tomoq|yo\'tal|yutal|tumov|burun|quloq|ovoz|lor|gaymorit|angina)\b|tomog\'im|burunim|qulog\'im', normalized):
        return "LOR"
    # Gastroenterology
    if re.search(r'\b(qorin|oshqozon|jig\'ildon|gastrit|gepatit|jigar)\b|qornim|ko\'ngil\s*ayn|ich\s*ket', normalized):
        return "Gastroenterologiya"
    # Pediatrics
    if re.search(r'\b(bola|chaqaloq|pediatr)\b|bolam|bolamda', normalized):
        return "Pediatriya"
        
    return "Terapiya"


def find_best_doctors_for_specialty(specialty_name, limit=3):
    """
    Finds top available doctors in Tashkent matching the specialty,
    sorted by shortest queue / least wait time.
    """
    today = timezone.localdate()
    
    query = Doctor.objects.select_related('user', 'clinic', 'department').prefetch_related('specialties').filter(is_active_today=True)
    
    # Try multiple keyword matches
    lookup_keywords = [specialty_name]
    if '(' in specialty_name:
        lookup_keywords.append(specialty_name.split('(')[0].strip())
    if ' ' in specialty_name:
        lookup_keywords.append(specialty_name.split()[0].strip())

    matched = Doctor.objects.none()
    for kw in lookup_keywords:
        if kw:
            found = query.filter(specialties__name__icontains=kw).distinct()
            if found.exists():
                matched = found
                break

    if not matched.exists():
        matched = query.all()

    doctor_list = []
    for doc in matched:
        waiting_count = QueueTicket.objects.filter(doctor=doc, date=today, status='waiting').count()
        est_wait = (waiting_count + 1) * doc.avg_consultation_time
        doctor_list.append({
            'id': doc.id,
            'full_name': doc.full_name,
            'clinic_name': doc.clinic.name,
            'room_number': doc.room_number,
            'primary_specialty': doc.get_primary_specialty(),
            'avatar_url': doc.avatar_url,
            'consultation_fee': str(doc.consultation_fee),
            'avg_consultation_time': doc.avg_consultation_time,
            'waiting_count': waiting_count,
            'estimated_wait_minutes': est_wait,
        })

    doctor_list.sort(key=lambda x: (x['waiting_count'], x['estimated_wait_minutes']))
    return doctor_list[:limit]
