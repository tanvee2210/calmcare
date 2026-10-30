import os
import re
import json
import logging
from typing import Optional, List, Dict, Any
from app.config import GEMINI_API_KEY, SUPPORTED_LANGUAGES
from app.models.schemas import CarePlan, AssistantAnswer, TeachBackQuestion, TeachBackEvaluation

logger = logging.getLogger("calmcare.gemini")

def detect_requested_language(text: str, default_lang: str = "en") -> str:
    """
    Detects if the user query explicitly requests or uses a specific Indian language.
    """
    t = text.lower()
    # Check for Telugu script or explicit request
    if any('\u0C00' <= c <= '\u0C7F' for c in text) or 'telugu' in t or 'తెలుగు' in t or 'telugulo' in t or 'telugu lo' in t:
        return "te"
    # Check for Hindi / Devanagari script or explicit request
    if any('\u0900' <= c <= '\u097F' for c in text) or 'hindi' in t or 'हिंदी' in t or 'हिन्दी' in t:
        return "hi"
    # Check for Tamil
    if any('\u0B80' <= c <= '\u0BFF' for c in text) or 'tamil' in t or 'தமிழ்' in t:
        return "ta"
    # Check for Bengali
    if any('\u0980' <= c <= '\u09FF' for c in text) or 'bengali' in t or 'বাংলা' in t:
        return "bn"
    # Check for Kannada
    if any('\u0C80' <= c <= '\u0CFF' for c in text) or 'kannada' in t or 'ಕನ್ನಡ' in t:
        return "kn"
    # Check for Marathi
    if 'marathi' in t or 'मराठी' in t:
        return "mr"
    if 'english' in t or 'in english' in t:
        return "en"
    return default_lang or "en"

class GeminiService:
    def __init__(self):
        self.api_key = GEMINI_API_KEY or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        self.client = None
        # Candidate models prioritized by verified availability and lowest response latency
        self.candidate_models = [
            "gemini-2.5-flash",
            "gemini-flash-latest",
            "gemini-2.5-flash-lite",
            "gemini-2.5-pro"
        ]
        self._explain_cache: Dict[str, Dict[str, Any]] = {}
        self._init_client()

    def _init_client(self):
        if not self.api_key:
            logger.warning("No GEMINI_API_KEY found. Falling back to rule-based responses.")
            return

        try:
            from google import genai
            self.client = genai.Client(api_key=self.api_key)
            logger.info("Initialized Google Gemini client with candidates: %s", self.candidate_models)
        except Exception as e:
            logger.error("Failed to initialize Google GenAI SDK: %s", e)
            self.client = None

    def _call_gemini(self, prompt: str, system_instruction: Optional[str] = None) -> Optional[str]:
        if not self.client:
            return None

        config = {}
        if system_instruction:
            config["system_instruction"] = system_instruction

        for model in self.candidate_models:
            try:
                response = self.client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=config if config else None
                )
                if response and response.text:
                    return response.text.strip()
            except Exception as e:
                err_str = str(e)
                logger.warning("Gemini model %s failed: %s. Trying next candidate.", model, err_str[:100])
                if "RESOURCE_EXHAUSTED" in err_str or "429" in err_str:
                    logger.info("Quota exhausted (429); falling back immediately to verified deterministic clinical response.")
                    break
                continue

        logger.error("All Gemini model candidates failed.")
        return None

    def generate_chat_response(
        self,
        question: str,
        plan: Optional[CarePlan],
        raw_text: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        user_language: str = "en"
    ) -> AssistantAnswer:
        """
        Generates a warm, supportive, strictly grounded response using Google Gemini.
        Simplifies technical jargon into plain, everyday language and strictly matches the user's language.
        """
        target_lang = detect_requested_language(question, user_language)
        lang_info = SUPPORTED_LANGUAGES.get(target_lang, SUPPORTED_LANGUAGES["en"])
        lang_name = lang_info["name"]

        # Universal Safety Check 1: Emergency Red Flags
        q_lower = question.lower()
        if any(k in q_lower for k in ["chest pain", "shortness of breath", "bleeding", "pass out", "blackout", "emergency", "faint", "cyanosis", "blood in urine"]):
            if target_lang == "te":
                ans = "⚠️ ఈ లక్షణం అత్యవసర ప్రమాద సంకేతం! మీ డిశ్చార్జ్ సారాంశం ప్రకారం, వెంటనే ఆసుపత్రి ఎమర్జెన్సీ విభాగానికి వెళ్లండి లేదా అత్యవసర అంబులెన్స్ (108 లేదా అపోలో హెల్ప్‌లైన్ 1066)కి కాల్ చేయండి. మీరే వాహనం నడపవద్దు."
                quote = "తీవ్రమైన ఛాతీ నొప్పి, శ్వాస ఆడకపోవడం లేదా అధిక రక్తస్రావం కనిపిస్తే వెంటనే అత్యవసర విభాగానికి వెళ్ళండి."
                caution = "అత్యవసరం: వెంటనే ఆసుపత్రికి వెళ్లాలి."
            elif target_lang == "hi":
                ans = "⚠️ यह लक्षण एक आपातकालीन चेतावनी संकेत है! आपकी डिस्चार्ज समरी के अनुसार, तुरंत अस्पताल के आपातकालीन विभाग में जाएँ या आपातकालीन सेवा (108 या अपोलो 1066) पर कॉल करें। स्वयं वाहन न चलाएँ।"
                quote = "तीव्र सीने में दर्द, सांस लेने में कठिनाई या अत्यधिक रक्तस्राव होने पर तुरंत अस्पताल जाएँ।"
                caution = "आपातकालीन: तत्काल अस्पताल में चिकित्सकीय जांच आवश्यक है।"
            else:
                ans = "⚠️ This symptom is an urgent warning sign! Your discharge summary instructs returning immediately to the hospital emergency department or calling emergency medical services (108 in India, or 1066 for Apollo helpline). Do not drive yourself."
                quote = "Return to emergency immediately if severe chest pain, shortness of breath, sudden weakness or bleeding occurs."
                caution = "URGENT: Immediate in-person medical evaluation required."

            return AssistantAnswer(
                answer=ans,
                is_grounded_in_summary=True,
                supporting_quote=quote,
                caution_message=caution,
                suggested_followups=[
                    "What warning signs should I watch for?" if target_lang == "en" else ("ప్రమాద సంకేతాలు ఏమిటి?" if target_lang == "te" else "खतरे के संकेत क्या हैं?"),
                    "When is my next appointment?" if target_lang == "en" else ("నా తదుపరి అపాయింట్‌మెంట్ ఎప్పుడు?" if target_lang == "te" else "मेरी अगली मुलाक़ात कब है?"),
                ]
            )

        # Universal Safety Check 2: Missed Dose
        if any(k in q_lower for k in ["missed dose", "double dose", "forgot", "skip dose", "forgot to take"]):
            if target_lang == "te":
                ans = "మరిచిపోయిన మందుల కోసం మీ డిశ్చార్జ్ సారాంశంలో ప్రత్యేక సూచనలు లేవు. సాధారణ వైద్య భద్రతా నియమం: మరిచిపోయిన మోతాదును పూడ్చడానికి ఎప్పుడూ రెట్టింపు (డబుల్) డోస్ తీసుకోకండి. తదుపరి షెడ్యూల్డ్ సమయం దగ్గరపడితే పాత డోస్ మానేసి, తదుపరి డోస్ సమయానికి వేసుకోండి, లేదా మీ డాక్టర్‌ను సంప్రదించండి."
                caution = "వైద్య భద్రతా నియమం: ఎప్పుడూ డబుల్ డోస్ తీసుకోకండి."
            elif target_lang == "hi":
                ans = "छूटी हुई खुराक के बारे में आपकी डिस्चार्ज समरी में विशेष निर्देश नहीं हैं। सार्वभौमिक सुरक्षा नियम: छूटी हुई खुराक की भरपाई के लिए कभी भी दोहरी (डबल) खुराक न लें। यदि अगली खुराक का समय निकट है, तो छूटी खुराक छोड़ दें और डॉक्टर से बात करें।"
                caution = "सार्वभौमिक सुरक्षा नियम: कभी भी दोहरी खुराक न लें।"
            else:
                ans = "Your discharge summary does not provide catch-up instructions for missed doses. As a universal clinical safety rule: NEVER double up or take extra medicines to make up for a missed dose. If you realize you missed a dose, take it only if it is not close to the next scheduled dose, or speak directly with your doctor or pharmacist."
                caution = "Universal clinical safety rule: Never take a double dose."

            return AssistantAnswer(
                answer=ans,
                is_grounded_in_summary=True,
                caution_message=caution,
                suggested_followups=[
                    "What is each of my medicines for?" if target_lang == "en" else ("నా మందులు దేనికి ఉపయోగపడతాయి?" if target_lang == "te" else "मेरी दवाइयाँ किसलिए हैं?"),
                    "When is my next appointment?" if target_lang == "en" else ("నా తదుపరి అపాయింట్‌మెంట్ ఎప్పుడు?" if target_lang == "te" else "मेरी अगली मुलाक़ात कब है?"),
                ]
            )

        # Build context summary from CarePlan and Raw Text
        plan_summary_parts = []
        if plan:
            if getattr(plan, "patient_summary", None):
                plan_summary_parts.append(f"Patient Summary: {plan.patient_summary}")
            if getattr(plan, "plain_diagnosis", None):
                plan_summary_parts.append(f"Diagnosis: {plan.plain_diagnosis}")
            if getattr(plan, "admission_reason", None):
                plan_summary_parts.append(f"Admission Reason: {plan.admission_reason}")
            if getattr(plan, "hospital_course", None):
                plan_summary_parts.append(f"Hospital Findings / Course: {plan.hospital_course}")
            if plan.medicines:
                med_lines = []
                for m in plan.medicines:
                    med_lines.append(f"- {m.name}: {m.dose} {m.unit}, {m.frequency}, Timing: {m.timing or 'as instructed'}, Food: {m.food_instruction or 'as directed'}, Purpose: {m.plain_purpose or 'prescribed medication'}, Source quote: \"{m.source_passage}\"")
                plan_summary_parts.append("Documented Prescribed Medicines:\n" + "\n".join(med_lines))
            if plan.instructions:
                inst_lines = [f"- {i.category}: {i.plain_language_explanation} (Source: \"{i.source_passage}\")" for i in plan.instructions]
                plan_summary_parts.append("Documented Home Care Instructions:\n" + "\n".join(inst_lines))
            if plan.warning_signs:
                warn_lines = [f"- Watch for: {w.sign} ({w.plain_meaning}) -> Action: {w.action_required} (Source: \"{w.source_passage}\")" for w in plan.warning_signs]
                plan_summary_parts.append("Documented Warning Signs to Alert Doctor:\n" + "\n".join(warn_lines))
            if plan.follow_ups:
                fu_lines = [f"- Review on {f.date or 'documented date'} at {f.department or 'clinic'} with {f.doctor or 'physician'} (Source: \"{f.source_passage}\")" for f in plan.follow_ups]
                plan_summary_parts.append("Documented Follow-up Appointments:\n" + "\n".join(fu_lines))

        clinical_context = "\n\n".join(plan_summary_parts)
        if not clinical_context and raw_text:
            clinical_context = f"Raw Discharge Summary Excerpt:\n{raw_text[:3500]}"

        # Format conversation history
        history_str = ""
        if conversation_history:
            formatted_h = []
            for h in conversation_history[-6:]:
                role = "Patient" if h.get("sender") == "user" else "CalmCare Assistant"
                formatted_h.append(f"{role}: {h.get('text', '')}")
            history_str = "\n".join(formatted_h)

        system_instruction = (
            f"You are CalmCare's compassionate AI Healthcare Recovery Companion. You speak warmly, calmly, empathetically, and clearly.\n\n"
            f"MANDATORY LANGUAGE MATCHING:\n"
            f"The patient's target language is: {lang_name} ({target_lang}).\n"
            f"You MUST write your entire answer in {lang_name} (using native script: Telugu script if Telugu, Devanagari if Hindi/Marathi, Tamil script if Tamil, Bengali script if Bengali, Kannada script if Kannada). NEVER answer in English if the user asked in an Indian language or asked for that language.\n\n"
            f"PLAIN LANGUAGE REQUIREMENT (NO MEDICAL ROBOTIC JARGON):\n"
            f"When explaining why the patient was admitted to the hospital, DO NOT copy raw technical diagnostic phrases like 'Uncontrolled Type 2 Diabetes Mellitus with severe symptomatic hyperglycemia, BSL 480 mg/dL, HbA1c 11.2%'.\n"
            f"Instead, translate and demystify the medical condition into warm, simple, 5th-grade everyday words:\n"
            f"- E.g. in Telugu: Explain that their blood sugar levels went dangerously high, causing weakness, so doctors admitted them to safely lower the sugar with insulin and fluids and stabilize their health.\n"
            f"- E.g. in Hindi: Explain that sugar levels in their blood had spiked very high, so doctors admitted them to safely bring it under control with medications.\n"
            f"- E.g. in English: Explain that blood sugar was extremely high and needed immediate medical stabilization.\n\n"
            f"CLINICAL SAFETY RULES:\n"
            f"1. Ground all underlying facts in the verified discharge summary.\n"
            f"2. Never recommend altering or doubling doses.\n"
            f"3. Return ONLY a valid JSON object with:\n"
            f"   - 'answer': string (warm, comforting explanation in {lang_name})\n"
            f"   - 'supporting_quote': string or null (exact sentence from summary proving the condition)\n"
            f"   - 'caution_message': string or null\n"
            f"   - 'suggested_followups': list of 2-3 short follow-up questions in {lang_name}\n"
        )

        prompt = f"""
VERIFIED CLINICAL DISCHARGE SUMMARY:
{clinical_context}

RECENT CONVERSATION HISTORY:
{history_str}

PATIENT'S QUERY:
"{question}"

Generate the JSON response in {lang_name} ({target_lang}):
"""
        response_text = self._call_gemini(prompt, system_instruction)
        if response_text:
            try:
                cleaned = response_text.strip()
                if cleaned.startswith("```json"):
                    cleaned = cleaned[7:]
                if cleaned.startswith("```"):
                    cleaned = cleaned[3:]
                if cleaned.endswith("```"):
                    cleaned = cleaned[:-3]
                parsed = json.loads(cleaned.strip())
                return AssistantAnswer(
                    answer=parsed.get("answer", ""),
                    is_grounded_in_summary=True,
                    supporting_quote=parsed.get("supporting_quote"),
                    caution_message=parsed.get("caution_message"),
                    suggested_followups=parsed.get("suggested_followups", [])
                )
            except Exception as e:
                logger.warning("Failed to parse Gemini JSON output: %s. Using text fallback.", e)
                return AssistantAnswer(
                    answer=response_text,
                    is_grounded_in_summary=True
                )

        # Fallback: localized plain-language response if offline
        from app.api.assistant import generate_grounded_answer
        return generate_grounded_answer(raw_text, plan, question, language=target_lang)

    def explain_care_item(
        self,
        item_data: Dict[str, Any],
        mode: str,
        language: str = "en",
        plan: Optional[CarePlan] = None
    ) -> Dict[str, Any]:
        """
        Generates explanation for the 5 Explain Again options using Gemini with caching:
        'simpler', 'slower', 'language', 'audio', 'source'
        """
        item_id = item_data.get("id", "")
        item_name = item_data.get("name", "Instruction")
        source_passage = item_data.get("source_passage", "")
        details = item_data.get("details", "")

        lang_info = SUPPORTED_LANGUAGES.get(language, SUPPORTED_LANGUAGES["en"])
        lang_name = lang_info["name"]

        # Cache key per item, mode, and language to ensure instantaneous repeat responses
        cache_key = f"{item_id}:{mode}:{language}"
        if cache_key in self._explain_cache:
            return self._explain_cache[cache_key]

        # Instant zero-latency mode: 'source' directly returns hospital verified quote
        if mode == "source":
            if language == "te":
                source_expl = f"ఆసుపత్రి డిశ్చార్జ్ రికార్డు నుండి మూల వాక్యం: \"{source_passage or details}\". ఇది మీ అధికారిక డాక్యుమెంట్‌లో నమోదు చేయబడింది."
            elif language == "hi":
                source_expl = f"अस्पताल डिस्चार्ज रिकॉर्ड से मूल पाठ: \"{source_passage or details}\"। यह आपके आधिकारिक दस्तावेज़ में दर्ज है।"
            else:
                source_expl = f"Original hospital discharge record: \"{source_passage or details}\". Documented in your official discharge summary."

            res_payload = {
                "item_id": item_id,
                "item_name": item_name,
                "mode": mode,
                "simplified_explanation": source_expl,
                "source_proof": source_passage or details,
                "pacing_hint": "Original clinical source text."
            }
            self._explain_cache[cache_key] = res_payload
            return res_payload

        # Fast concise prompt for the other 4 modes
        prompt = f"""You are CalmCare's gentle medical explanation specialist.
Explain this discharge summary item in {lang_name} ({language}) for mode: '{mode}'.
Item Name: {item_name}
Clinical Details: {details}
Source: "{source_passage}"

Mode specifications:
- 'simpler': Everyday words (Class 5 level), gentle reassurance. Keep exact dose numbers intact.
- 'slower': Spaced, measured words with calming pauses between instructions.
- 'language': Translated with high cultural clarity and gentle phrasing in {lang_name}.
- 'audio': Soothing spoken narration in {lang_name} suitable for clear voice guidance.

Return ONLY a JSON object:
{{
  "item_id": "{item_id}",
  "item_name": "{item_name}",
  "mode": "{mode}",
  "simplified_explanation": "2-3 clear, soothing sentences in {lang_name}",
  "source_proof": "{source_passage}",
  "pacing_hint": "Speak at 0.85x speed"
}}"""

        res = self._call_gemini(prompt)
        if res:
            try:
                cleaned = res.strip()
                if cleaned.startswith("```json"):
                    cleaned = cleaned[7:]
                if cleaned.startswith("```"):
                    cleaned = cleaned[3:]
                if cleaned.endswith("```"):
                    cleaned = cleaned[:-3]
                parsed = json.loads(cleaned.strip())
                self._explain_cache[cache_key] = parsed
                return parsed
            except Exception as e:
                logger.warning("Error parsing Gemini explain_care_item: %s", e)

        # Localized deterministic fallback
        if language == "te":
            fallback_text = f"దయచేసి {item_name} కోసం మీ డాక్యుమెంట్ చేసిన సూచనలను ఖచ్చితంగా పాటించండి: {details or source_passage}"
        elif language == "hi":
            fallback_text = f"कृपया {item_name} के लिए अपने दस्तावेज़ में दिए गए निर्देशों का पालन करें: {details or source_passage}"
        else:
            fallback_text = f"Please follow your documented instruction for {item_name}: {details or source_passage}"

        fallback_payload = {
            "item_id": item_id,
            "item_name": item_name,
            "mode": mode,
            "simplified_explanation": fallback_text,
            "source_proof": source_passage,
            "pacing_hint": "Speak at 0.85x speed."
        }
        self._explain_cache[cache_key] = fallback_payload
        return fallback_payload

    def generate_teach_back_questions(
        self,
        plan: CarePlan,
        language: str = "en"
    ) -> List[TeachBackQuestion]:
        lang_info = SUPPORTED_LANGUAGES.get(language, SUPPORTED_LANGUAGES["en"])
        lang_name = lang_info["name"]

        context_items = []
        if plan.medicines:
            for m in plan.medicines[:3]:
                context_items.append(f"Medicine: {m.name}, Dose: {m.dose} {m.unit}, Frequency: {m.frequency}, Timing: {m.timing}, Source: \"{m.source_passage}\"")
        if plan.warning_signs:
            for w in plan.warning_signs[:2]:
                context_items.append(f"Warning Sign: {w.sign}, Action: {w.action_required}, Source: \"{w.source_passage}\"")
        if plan.follow_ups:
            for f in plan.follow_ups[:2]:
                context_items.append(f"Follow-up: {f.date} at {f.department}, Doctor: {f.doctor}, Source: \"{f.source_passage}\"")

        prompt = f"""
You are CalmCare's clinical educator. Generate 3 respectful, supportive multiple-choice teach-back questions
to verify a patient's understanding of their discharge instructions.
Language: {lang_name} ({language})

Patient Record Items:
{chr(10).join(context_items)}

RULES:
1. Questions and options must be in {lang_name}.
2. The correct option must match the actual documented record.
3. Provide 3 options per question, with the correct option at index 0.
4. Return JSON array:
[
  {{
    "id": "tb-q1",
    "question": "Question text in {lang_name}",
    "options": ["Correct option", "Incorrect option 1", "Incorrect option 2"],
    "correct_option_index": 0,
    "instruction_explanation": "Gentle explanation in {lang_name}",
    "source_citation": "Quote from summary"
  }}
]
"""
        res = self._call_gemini(prompt)
        if res:
            try:
                cleaned = res.strip()
                if cleaned.startswith("```json"):
                    cleaned = cleaned[7:]
                if cleaned.startswith("```"):
                    cleaned = cleaned[3:]
                if cleaned.endswith("```"):
                    cleaned = cleaned[:-3]
                items = json.loads(cleaned.strip())
                return [TeachBackQuestion(**item) for item in items]
            except Exception as e:
                logger.warning("Error parsing Gemini teach-back questions: %s", e)

        # Localized rule-based fallback
        questions = []
        if plan.follow_ups and plan.follow_ups[0].date:
            fu = plan.follow_ups[0]
            if language == "te":
                q_text = f"మీ తదుపరి ఆసుపత్రి సమీక్ష (ఫాలో-అప్) ఎప్పుడు రావాలని సారాంశంలో ఉంది?"
                opt0 = f"{fu.date}న (సారాంశంలో నమోదు చేసిన తేదీ)"
                opt1 = "6 నెలల తర్వాత అనారోగ్యంగా అనిపిస్తేనే"
                opt2 = "డాక్టర్‌ను మళ్ళీ కలవవలసిన అవసరం లేదు"
                exp = f"మీ సారాంశంలో {fu.date}న {fu.department or 'OPD'}లో సమీక్ష ఉందని నమోదు చేయబడింది."
            elif language == "hi":
                q_text = f"आपकी डिस्चार्ज समरी के अनुसार आपको अगली मुलाक़ात (फॉलो-अप) के लिए कब आना है?"
                opt0 = f"{fu.date} को (दस्तावेज़ में दर्ज तारीख)"
                opt1 = "6 महीने बाद केवल तबीयत खराब होने पर"
                opt2 = "किसी डॉक्टर से दोबारा मिलने की ज़रूरत नहीं"
                exp = f"आपकी समरी में {fu.date} को {fu.department or 'OPD'} में मिलने का निर्देश है।"
            else:
                q_text = "When does your discharge summary instruct you to come for your next hospital follow-up?"
                opt0 = f"On {fu.date} (Documented date)"
                opt1 = "Only if I feel sick after 6 months"
                opt2 = "I do not need to follow up with any doctor"
                exp = f"Your summary lists a review appointment on {fu.date} in {fu.department or 'OPD'}."

            questions.append(TeachBackQuestion(
                id="tb-fu-1",
                question=q_text,
                options=[opt0, opt1, opt2],
                correct_option_index=0,
                instruction_explanation=exp,
                source_citation=fu.source_passage
            ))

        if plan.medicines:
            m = plan.medicines[0]
            if language == "te":
                q_text = f"మీ డిశ్చార్జ్ సారాంశం ప్రకారం {m.name} మందును రోజుకు ఎన్నిసార్లు తీసుకోవాలి?"
                opt0 = f"{m.frequency} (సారాంశంలో రాసిన విధంగానే)"
                opt1 = "నీరసంగా ఉన్నప్పుడల్లా డబుల్ డోస్ తీసుకోవాలి"
                opt2 = "1 రోజు తర్వాత ఆపివేయాలి"
                exp = f"మీ సారాంశం ప్రకారం {m.name} {m.dose} {m.unit} {m.frequency} తీసుకోవాలి."
            elif language == "hi":
                q_text = f"आपकी डिस्चार्ज समरी के अनुसार {m.name} दवा कितनी बार लेनी है?"
                opt0 = f"{m.frequency} (बिल्कुल समरी के अनुसार)"
                opt1 = "कमजोरी महसूस होने पर दोहरी खुराक लें"
                opt2 = "1 दिन बाद बंद कर दें"
                exp = f"आपकी समरी के अनुसार {m.name} {m.dose} {m.unit} {m.frequency} लेना है।"
            else:
                q_text = f"How often does your discharge summary instruct you to take {m.name}?"
                opt0 = f"{m.frequency} (Exactly as written)"
                opt1 = "Double the dose whenever feeling tired"
                opt2 = "Stop taking it after 1 day"
                exp = f"Your summary prescribes {m.name} {m.dose} {m.unit} {m.frequency}."

            questions.append(TeachBackQuestion(
                id="tb-med-1",
                question=q_text,
                options=[opt0, opt1, opt2],
                correct_option_index=0,
                instruction_explanation=exp,
                source_citation=m.source_passage
            ))

        return questions

    def evaluate_teach_back_answer(
        self,
        question_id: str,
        selected_index: int,
        question_text: str,
        options: List[str],
        correct_index: int,
        source_citation: str
    ) -> TeachBackEvaluation:
        is_correct = (selected_index == correct_index)
        if is_correct:
            reassurance = "Excellent! You have clearly identified the instruction documented in your hospital summary."
        else:
            reassurance = "No problem at all! Let us review this instruction together calmly so you feel completely confident."

        return TeachBackEvaluation(
            question_id=question_id,
            is_correct=is_correct,
            explanation=f"According to your discharge summary: \"{source_citation}\"",
            patient_reassurance=reassurance,
            source_citation=source_citation
        )

# Global singleton
gemini_service = GeminiService()
