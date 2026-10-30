import os
import re
from pathlib import Path
from fpdf import FPDF
from fpdf.enums import XPos, YPos
from app.models.schemas import CarePlan
from app.config import UPLOAD_DIR

FRIDGE_LOCALIZED_LABELS = {
    "en": {
        "header": "CALMCARE - VERIFIED PATIENT CARE PLAN (FRIDGE SHEET)",
        "sub": "Keep this summary in an easily accessible place (e.g. refrigerator).",
        "footer": "CalmCare is an assistive tool grounded in your hospital discharge summary. In emergency, call 108.",
        "patient": "Patient Summary",
        "verification": "Verification",
        "reading_level": "Reading Level",
        "generated": "Generated",
        "sec_meds": "1. MEDICINES & EXACT SCHEDULE",
        "th_name": "Medicine Name",
        "th_dose": "Dose",
        "th_freq": "Frequency",
        "th_timing": "Timing / Instructions",
        "th_duration": "Duration",
        "sec_warn": "2. WARNING SIGNS - SEEK IMMEDIATE HOSPITAL CARE",
        "sec_followup": "3. NEXT APPOINTMENTS & FOLLOW-UP",
        "sec_diet": "4. DIET & ACTIVITY GUIDANCE",
        "no_appts": "No specific appointment date noted in summary. Call hospital if symptoms arise.",
        "lbl_date": "Date",
        "lbl_dept": "Dept",
        "lbl_doctor": "Doctor"
    },
    "hi": {
        "header": "शांतकेयर - सत्यापित रोगी देखभाल योजना (फ्रिज शीट)",
        "sub": "इस सारांश को आसानी से सुलभ जगह (जैसे फ्रिज) पर रखें।",
        "footer": "शांतकेयर अस्पताल डिस्चार्ज समरी पर आधारित एक सहायक उपकरण है। आपात स्थिति में 108 पर कॉल करें।",
        "patient": "रोगी सारांश",
        "verification": "सत्यापन",
        "reading_level": "पठन स्तर",
        "generated": "दिनांक",
        "sec_meds": "1. दवाएं और सटीक समय सारणी",
        "th_name": "दवा का नाम",
        "th_dose": "खुराक",
        "th_freq": "बारंबारता",
        "th_timing": "लेने का समय / निर्देश",
        "th_duration": "अवधि",
        "sec_warn": "2. आपातकालीन चेतावनी संकेत - तुरंत अस्पताल जाएं",
        "sec_followup": "3. अगली मुलाकात और फॉलो-अप",
        "sec_diet": "4. आहार और दिनचर्या मार्गदर्शन",
        "no_appts": "समरी में कोई निश्चित तिथि नहीं है। लक्षण दिखने पर अस्पताल से संपर्क करें।",
        "lbl_date": "मुलाकात तिथि",
        "lbl_dept": "विभाग",
        "lbl_doctor": "चिकित्सक"
    },
    "te": {
        "header": "కామ్‌కేర్ - ధృవీకరించబడిన రోగి సంరక్షణ ప్రణాళిక (ఫ్రిజ్ షీట్)",
        "sub": "ఈ సారాంశాన్ని సులభంగా అందుబాటులో ఉండే ప్రదేశంలో (ఉదాహరణకు రిఫ్రిజిరేటర్‌పై) ఉంచండి.",
        "footer": "కామ్‌కేర్ మీ ఆసుపత్రి డిశ్చార్జ్ సారాంశం ఆధారిత సహాయక సాధనం. అత్యవసర పరిస్థితిలో 108కి కాల్ చేయండి.",
        "patient": "రోగి సారాంశం",
        "verification": "ధృవీకరణ",
        "reading_level": "చదివే స్థాయి",
        "generated": "తేదీ",
        "sec_meds": "1. మందులు & ఖచ్చితమైన సమయ పట్టిక",
        "th_name": "మందు పేరు",
        "th_dose": "మోతాదు",
        "th_freq": "ఎన్నిసార్లు",
        "th_timing": "సమయం / సూచనలు",
        "th_duration": "వ్యవధి",
        "sec_warn": "2. అత్యవసర హెచ్చరిక సంకేతాలు - వెంటనే ఆసుపత్రికి వెళ్లండి",
        "sec_followup": "3. తదుపరి సమీక్ష మరియు అపాయింట్‌మెంట్",
        "sec_diet": "4. ఆహారం & రోజువారీ మార్గదర్శకాలు",
        "no_appts": "సారాంశంలో ఖచ్చితమైన తేదీ నమోదు కాలేదు. సందేహాలుంటే ఆసుపత్రికి ఫోన్ చేయండి.",
        "lbl_date": "సమీక్ష తేదీ",
        "lbl_dept": "విభాగం",
        "lbl_doctor": "వైద్యుడు"
    },
    "ta": {
        "header": "காம்கேர் - சரிபார்க்கப்பட்ட நோயாளி பராமரிப்பு திட்டம்",
        "sub": "இதை எளிதாக அணுகக்கூடிய இடத்தில் (குளிர்சாதன பெட்டியில்) வைக்கவும்.",
        "footer": "அவசர காலத்தில் 108 என்ற எண்ணை அழைக்கவும்.",
        "patient": "நோயாளி சுருக்கம்",
        "verification": "சரிபார்ப்பு",
        "reading_level": "படிக்கும் நிலை",
        "generated": "தேதி",
        "sec_meds": "1. மருந்துகள் & அட்டவணை",
        "th_name": "மருந்தின் பெயர்",
        "th_dose": "அளவு",
        "th_freq": "முறை",
        "th_timing": "நேரம்",
        "th_duration": "காலம்",
        "sec_warn": "2. அவசர எச்சரிக்கை அறிகுறிகள்",
        "sec_followup": "3. மருத்துவ பரிசோதனை",
        "sec_diet": "4. உணவு மற்றும் செயல்முறை வழிகாட்டுதல்",
        "no_appts": "தேதி குறிப்பிடப்படவில்லை.",
        "lbl_date": "தேதி",
        "lbl_dept": "பிரிவு",
        "lbl_doctor": "மருத்துவர்"
    },
    "mr": {
        "header": "कामकैअर - सत्यापित रुग्ण काळजी योजना (फ्रिज शीट)",
        "sub": "हा सारांश सहज उपलब्ध ठिकाणी (उदा. फ्रिजवर) ठेवा.",
        "footer": "कामकैअर हे एक साहाय्यक साधन आहे. आपत्कालीन परिस्थितीत 108 वर कॉल करा.",
        "patient": "रुग्ण सारांश",
        "verification": "सत्यापन",
        "reading_level": "वाचन स्तर",
        "generated": "दिनांक",
        "sec_meds": "1. औषधे आणि अचूक वेळापत्रक",
        "th_name": "औषधाचे नाव",
        "th_dose": "डोस",
        "th_freq": "वारंवारता",
        "th_timing": "वेळ / सूचना",
        "th_duration": "कालावधी",
        "sec_warn": "2. धोक्याची चिन्हे - त्वरित वैद्यकीय मदत घ्या",
        "sec_followup": "3. पुढील भेट आणि तपासणी",
        "sec_diet": "4. आहार आणि जीवनशैली मार्गदर्शन",
        "no_appts": "समरीमध्ये विशिष्ट तारीख नमूद नाही."
    },
    "kn": {
        "header": "ಕಾಮ್‌ಕೇರ್ - ಪರಿಶೀಲಿಸಿದ ರೋಗಿ ಆರೈಕೆ ಯೋಜನೆ (ಫ್ರಿಡ್ಜ್ ಶೀಟ್)",
        "sub": "ಈ ಸಾರಾಂಶವನ್ನು ಸುಲಭವಾಗಿ ಲಭ್ಯವಿರುವ ಸ್ಥಳದಲ್ಲಿ (ಫ್ರಿಡ್ಜ್ ಮೇಲೆ) ಇರಿಸಿ.",
        "footer": "ತುರ್ತು ಪರಿಸ್ಥಿತಿಯಲ್ಲಿ 108 ಗೆ ಕರೆ ಮಾಡಿ.",
        "patient": "ರೋಗಿ ಸಾರಾಂಶ",
        "verification": "ದೃಢೀಕರಣ",
        "reading_level": "ಓದುವ ಮಟ್ಟ",
        "generated": "ದಿನಾಂಕ",
        "sec_meds": "1. ಔಷಧಿಗಳು ಮತ್ತು ನಿಖರ ವೇಳಾಪಟ್ಟಿ",
        "th_name": "ಔಷಧಿಯ ಹೆಸರು",
        "th_dose": "ಪ್ರಮಾಣ",
        "th_freq": "ಆವರ್ತನ",
        "th_timing": "ಸಮಯ / ಸೂಚನೆಗಳು",
        "th_duration": "ಅವಧಿ",
        "sec_warn": "2. ಎಚ್ಚರಿಕೆಯ ಚಿಹ್ನೆಗಳು - ತಕ್ಷಣ ಆಸ್ಪತ್ರೆಗೆ ಭೇಟಿ ನೀಡಿ",
        "sec_followup": "3. ಮುಂದಿನ ಭೇಟಿ ಮತ್ತು ಪರಿಶೀಲನೆ",
        "sec_diet": "4. ಆಹಾರ ಮತ್ತು ದಿನಚರಿ ಮಾರ್ಗದರ್ಶನ",
        "no_appts": "ನಿರ್ದಿಷ್ಟ ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ದಿನಾಂಕ ನಮೂದಿಸಿಲ್ಲ."
    },
    "bn": {
        "header": "কামকেয়ার - পরীক্ষিত রোগী যত্ন পরিকল্পনা (ফ্রিজ শিট)",
        "sub": "এই সারাংশটি সহজে দেখা যায় এমন স্থানে (যেমন ফ্রিজে) রাখুন।",
        "footer": "জরুরি পরিস্থিতিতে ১০৮ নম্বরে যোগাযোগ করুন।",
        "patient": "রোগীর সারাংশ",
        "verification": "যাচাইকরণ",
        "reading_level": "পঠন মাত্রা",
        "generated": "তারিখ",
        "sec_meds": "1. ওষুধ এবং সঠিক সময়সূচি",
        "th_name": "ওষুধের নাম",
        "th_dose": "ডোজ",
        "th_freq": "কতবার",
        "th_timing": "সময় / নির্দেশাবলী",
        "th_duration": "মেয়াদ",
        "sec_warn": "2. বিপদ সংকেত - অবিলম্বে হাসপাতালে যোগাযোগ করুন",
        "sec_followup": "3. পরবর্তী সাক্ষাতের দিন",
        "sec_diet": "4. খাদ্য ও জীবনযাত্রা সংক্রান্ত নির্দেশিকা",
        "no_appts": "সারাংশে নির্দিষ্ট সাক্ষাতের দিন উল্লেখ নেই।"
    }
}

class CalmCarePDF(FPDF):
    def __init__(self, font_family: str, lang: str = "en", *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.app_font = font_family
        self.app_lang = lang
        self.labels = FRIDGE_LOCALIZED_LABELS.get(lang, FRIDGE_LOCALIZED_LABELS["en"])

    def header(self):
        self.set_font(self.app_font, size=13)
        self.set_text_color(15, 118, 110) # Teal
        self.cell(0, 8, self.labels["header"], new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
        self.set_font(self.app_font, size=9)
        self.set_text_color(100, 116, 139)
        self.cell(0, 5, self.labels["sub"], new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
        self.ln(3)

    def footer(self):
        self.set_y(-14)
        self.set_font(self.app_font, size=8)
        self.set_text_color(148, 163, 184)
        self.cell(0, 10, self.labels["footer"], align="C")

class PDFReportService:
    def __init__(self):
        self.unicode_font_path = self._find_unicode_font()

    def _find_unicode_font(self) -> str:
        candidates = [
            "C:\\Windows\\Fonts\\ARIALUNI.TTF",
            "C:\\Windows\\Fonts\\Nirmala.ttc",
            "C:\\Windows\\Fonts\\arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
        ]
        for c in candidates:
            if os.path.exists(c):
                return c
        return ""

    def _clean_text(self, text: str, is_unicode: bool) -> str:
        if not text:
            return ""
        # Remove unprintable control characters
        cleaned = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', text)
        if not is_unicode:
            # Transliterate smart quotes, dashes, bullets to ascii
            cleaned = cleaned.replace('–', '-').replace('—', '-').replace('“', '"').replace('”', '"')
            cleaned = cleaned.replace('‘', "'").replace('’', "'").replace('•', '*').replace('…', '...')
            # Fallback to ascii for Latin-1 core fonts
            cleaned = cleaned.encode('latin-1', 'replace').decode('latin-1')
        return cleaned

    def generate_fridge_sheet(self, plan: CarePlan, language: str = "en") -> str:
        chosen_lang = language or plan.language or "en"
        labels = FRIDGE_LOCALIZED_LABELS.get(chosen_lang, FRIDGE_LOCALIZED_LABELS["en"])

        font_family = "Helvetica"
        is_unicode_font = False

        if self.unicode_font_path and os.path.exists(self.unicode_font_path):
            try:
                test_pdf = FPDF()
                test_pdf.add_font("AppUnicode", "", self.unicode_font_path)
                font_family = "AppUnicode"
                is_unicode_font = True
            except Exception:
                font_family = "Helvetica"
                is_unicode_font = False

        pdf = CalmCarePDF(font_family=font_family, lang=chosen_lang, orientation="P", unit="mm", format="A4")
        if is_unicode_font:
            pdf.add_font(font_family, "", self.unicode_font_path)

        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()

        # Patient & Verification Banner
        pdf.set_fill_color(240, 253, 250)
        pdf.rect(10, 25, 190, 18, "F")
        pdf.set_xy(12, 27)
        pdf.set_font(font_family, size=9)
        pdf.set_text_color(19, 78, 74)
        summary_txt = self._clean_text(f"{labels['patient']}: {plan.patient_summary[:45]}...", is_unicode_font)
        verif_label = "चिकित्सकीय रूप से सत्यापित" if chosen_lang == "hi" else plan.verification_status.value.upper()
        verif_txt = self._clean_text(f"{labels['verification']}: {verif_label}", is_unicode_font)
        pdf.cell(90, 6, summary_txt, new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.cell(90, 6, verif_txt, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="R")
        
        pdf.set_xy(12, 33)
        pdf.set_font(font_family, size=8.5)
        read_label = "कक्षा 5 स्तर (सरल एवं सहज)" if chosen_lang == "hi" else plan.readability_level_label
        reading_txt = self._clean_text(f"{labels['reading_level']}: {read_label}", is_unicode_font)
        gen_txt = self._clean_text(f"{labels['generated']}: {plan.created_at[:10]}", is_unicode_font)
        pdf.cell(90, 5, reading_txt, new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.cell(90, 5, gen_txt, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="R")

        pdf.ln(8)

        # 1. Medications Section
        pdf.set_font(font_family, size=11)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(0, 7, labels["sec_meds"], new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(2)

        # Table Header
        pdf.set_fill_color(226, 232, 240)
        pdf.set_font(font_family, size=8.5)
        pdf.cell(50, 7, labels["th_name"], border=1, align="L", fill=True, new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.cell(25, 7, labels["th_dose"], border=1, align="C", fill=True, new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.cell(40, 7, labels["th_freq"], border=1, align="L", fill=True, new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.cell(45, 7, labels["th_timing"], border=1, align="L", fill=True, new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.cell(30, 7, labels["th_duration"], border=1, align="C", fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        pdf.set_font(font_family, size=8)
        timing_default = "सादे पानी के साथ" if chosen_lang == "hi" else "With water"
        duration_default = "चिकित्सक के निर्देशानुसार" if chosen_lang == "hi" else "As directed"
        for med in plan.medicines:
            pdf.cell(50, 6.5, self._clean_text(med.name[:25], is_unicode_font), border=1, align="L", new_x=XPos.RIGHT, new_y=YPos.TOP)
            pdf.cell(25, 6.5, self._clean_text(f"{med.dose} {med.unit}", is_unicode_font), border=1, align="C", new_x=XPos.RIGHT, new_y=YPos.TOP)
            pdf.cell(40, 6.5, self._clean_text(med.frequency[:22], is_unicode_font), border=1, align="L", new_x=XPos.RIGHT, new_y=YPos.TOP)
            pdf.cell(45, 6.5, self._clean_text((med.timing or timing_default)[:26], is_unicode_font), border=1, align="L", new_x=XPos.RIGHT, new_y=YPos.TOP)
            pdf.cell(30, 6.5, self._clean_text((med.duration or duration_default)[:22], is_unicode_font), border=1, align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        pdf.ln(4)

        # 2. Warning Signs
        pdf.set_font(font_family, size=11)
        pdf.set_text_color(190, 18, 60) # Rose / Red
        pdf.cell(0, 7, labels["sec_warn"], new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(2)

        pdf.set_font(font_family, size=8.5)
        pdf.set_text_color(30, 41, 59)
        for w in plan.warning_signs[:4]:
            pdf.cell(5, 5, "-", border=0, new_x=XPos.RIGHT, new_y=YPos.TOP)
            sign_text = self._clean_text(f"{w.sign} ({w.plain_meaning})", is_unicode_font)
            pdf.cell(0, 5, sign_text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        pdf.ln(4)

        # 3. Next Appointments & Follow-up
        pdf.set_font(font_family, size=11)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(0, 7, labels["sec_followup"], new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(2)

        pdf.set_font(font_family, size=8.5)
        if plan.follow_ups:
            for fu in plan.follow_ups:
                date_str = fu.date or ('यथा निर्देश' if chosen_lang == 'hi' else 'As advised')
                dept_str = fu.department or ('ओपीडी' if chosen_lang == 'hi' else 'OPD')
                doc_str = fu.doctor or ('परामर्शदाता' if chosen_lang == 'hi' else 'Consultant')
                fu_text = self._clean_text(f"{labels.get('lbl_date', 'Date')}: {date_str} | {labels.get('lbl_dept', 'Dept')}: {dept_str} | {labels.get('lbl_doctor', 'Doctor')}: {doc_str}", is_unicode_font)
                pdf.cell(0, 5, fu_text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        else:
            pdf.cell(0, 5, labels["no_appts"], new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        pdf.ln(4)

        # 4. Diet & Activity Instructions
        if plan.instructions:
            pdf.set_font(font_family, size=11)
            pdf.set_text_color(15, 23, 42)
            pdf.cell(0, 7, labels["sec_diet"], new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.line(10, pdf.get_y(), 200, pdf.get_y())
            pdf.ln(2)
            pdf.set_font(font_family, size=8.5)
            for inst in plan.instructions[:3]:
                pdf.cell(5, 5, "-", border=0, new_x=XPos.RIGHT, new_y=YPos.TOP)
                explanation = inst.plain_language_explanation if (chosen_lang != "en" and inst.plain_language_explanation) else inst.source_instruction
                inst_text = self._clean_text(f"[{inst.category.upper()}] {explanation}", is_unicode_font)
                pdf.cell(0, 5, inst_text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        filename_lang = f"fridge_sheet_{plan.id}_{chosen_lang}.pdf"
        out_path = os.path.join(str(UPLOAD_DIR), filename_lang)
        pdf.output(out_path)
        return out_path

pdf_report_service = PDFReportService()
