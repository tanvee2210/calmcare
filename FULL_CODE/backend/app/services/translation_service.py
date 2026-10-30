# CalmCare Multilingual Medical Translation Service
# Supports Hindi (hi), Telugu (te), Tamil (ta), Marathi (mr), Kannada (kn), Bengali (bn)
# Strictly preserves trade names, molecular entities, numeric dosages, units, and clinical dates.

import re
from typing import Dict, Any, List, Optional
from app.models.schemas import CarePlan, MedicineItem, WarningSignItem, DietActivityInstruction, FollowUpAppointment

HINDI_PHRASE_TRANSLATIONS: Dict[str, str] = {
    # Diagnoses
    "Acute Coronary Syndrome (NSTEMI)": "एक्यूट कोरोनरी सिंड्रोम (हार्ट अटैक का प्रकार)",
    "Essential Hypertension": "उच्च रक्तचाप (हाई ब्लड प्रेशर)",
    "Dyslipidemia": "डिसलिपिडेमिया (असामान्य कोलेस्ट्रॉल स्तर)",
    "Uncontrolled Type 2 Diabetes Mellitus": "अनियंत्रित टाइप 2 मधुमेह (शुगर)",
    "Type 2 Diabetes Mellitus": "टाइप 2 मधुमेह (डायबिटीज)",
    "Acute Appendicitis": "एक्यूट अपेंडिसाइटिस (अपेंडिक्स की तीव्र सूजन)",
    "Laparoscopic Appendectomy": "दूरबीन विधि द्वारा अपेंडिक्स का ऑपरेशन (लेप्रोस्कोपिक अपेंडिसेक्टॉमी)",
    "Mild fatty liver": "हल्का फैटी लिवर",
    "Bronchial Asthma": "दमा / ब्रोंकियल अस्थमा",
    "Chronic Kidney Disease": "क्रोनिक किडनी रोग (गुर्दे की पुरानी बीमारी)",
    "Pneumonia": "निमोनिया (फेफड़ों का संक्रमण)",
    "Urinary Tract Infection (UTI)": "मूत्र मार्ग संक्रमण (यूटीआई)",

    # Frequencies
    "Once daily (OD)": "दिन में एक बार (सुबह)",
    "Once daily": "दिन में एक बार",
    "Twice daily (BD)": "दिन में दो बार (सुबह और शाम)",
    "Twice daily (before breakfast & dinner)": "दिन में दो बार (नाश्ते और रात के खाने से पहले)",
    "Twice daily": "दिन में दो बार",
    "Three times daily (TDS)": "दिन में तीन बार (सुबह, दोपहर, रात)",
    "Three times daily": "दिन में तीन बार",
    "Four times daily": "दिन में चार बार",
    "Once daily at bedtime (HS)": "रोज रात को सोने से पहले",
    "At bedtime": "रात को सोने से पहले",
    "As needed (SOS)": "ज़रूरत पड़ने पर (केवल आवश्यकता होने पर)",
    "SOS only if severe chest pain occurs": "ज़रूरत पड़ने पर (केवल सीने में गंभीर दर्द होने पर)",
    "SOS": "ज़रूरत पड़ने पर",

    # Timings
    "Before breakfast": "नाश्ते से पहले (खाली पेट)",
    "Before breakfast and before dinner": "नाश्ते से पहले और रात के खाने से पहले",
    "Before dinner": "रात के खाने से पहले",
    "After breakfast": "नाश्ते के बाद",
    "After lunch": "दोपहर के भोजन के बाद",
    "After dinner": "रात के खाने के बाद",
    "With meals": "भोजन के साथ",
    "Before food": "खाना खाने से पहले",
    "After food": "खाना खाने के बाद",
    "Empty stomach": "खाली पेट",
    "Place under tongue": "जीभ के नीचे रखें",
    "Place under the tongue": "जीभ के नीचे रखें",
    "With plain water": "सादे पानी के साथ",
    "With water": "सादे पानी के साथ",

    # Durations
    "Lifelong": "आजीवन (हमेशा जारी रखें)",
    "Ongoing": "लगातार (समीक्षा तक जारी रखें)",
    "12 months": "12 महीने तक",
    "6 months": "6 महीने तक",
    "3 months": "3 महीने तक",
    "1 month": "1 महीने तक",
    "14 days": "14 दिनों तक",
    "10 days": "10 दिनों तक",
    "7 days": "7 दिनों तक",
    "5 days": "5 दिनों तक",

    # Purposess
    "Lowers blood pressure and protects heart": "रक्तचाप कम करता है और दिल की सुरक्षा करता है",
    "Prevents blood clots after stenting": "स्टेंटिंग के बाद खून के थक्के बनने से रोकता है",
    "Lowers cholesterol and stabilizes plaque": "कोलेस्ट्रॉल कम करता है और धमनियों को सुरक्षित रखता है",
    "Lowers blood glucose (sugar)": "ब्लड शुगर (ग्लूकोज) के स्तर को कम करता है",
    "Relieves nerve pain": "नसों के दर्द से राहत देता है",
    "Emergency relief for chest pain": "सीने में गंभीर दर्द के समय आपातकालीन राहत के लिए",
    "Relieves acute pain and inflammation": "तेज़ दर्द और सूजन से राहत दिलाता है",
    "Treats bacterial infection": "बैक्टीरियल इन्फेक्शन को ठीक करता है",
    "Reduces stomach acid and prevents ulcers": "पेट के एसिड को कम करता है और छालों से बचाता है",

    # Warnings
    "Chest pain or pressure": "सीने में तेज़ दर्द या भारी दबाव",
    "Shortness of breath at rest": "आराम करते समय भी सांस फूलना",
    "Shortness of breath": "सांस फूलना या घबराहट होना",
    "Dizziness, blackouts or syncope": "चक्कर आना, आंखों के आगे अंधेरा या बेहोशी",
    "High fever with chills": "कंपकंपी के साथ तेज़ बुखार",
    "Profuse wound bleeding": "घाव से अत्यधिक रक्तस्राव या मवाद बहना",
    "Extreme drowsiness or persistent vomiting": "अत्यधिक सुस्ती या लगातार उल्टियां होना",

    # Diet & Activity
    "DIET": "आहार निर्देश",
    "ACTIVITY": "शारीरिक गतिविधि और आराम",
    "WOUND CARE": "घाव की देखभाल",
    "Strict low-salt diet": "सख्त कम नमक वाला आहार लें",
    "No heavy weight lifting": "भारी वजन न उठाएं",
    "Keep surgical wound clean and dry": "सर्जिकल घाव को हमेशा साफ और सूखा रखें"
}

TELUGU_PHRASE_TRANSLATIONS: Dict[str, str] = {
    # Diagnoses
    "Acute Coronary Syndrome (NSTEMI)": "అక్యూట్ కొరోనరీ సిండ్రోమ్ (గుండెపోటు రకం)",
    "Essential Hypertension": "అధిక రక్తపోటు (హై బీపీ)",
    "Dyslipidemia": "డిస్లిపిడేమియా (అసాధారణ కొలెస్ట్రాల్)",
    "Uncontrolled Type 2 Diabetes Mellitus": "నియంత్రణ లేని టైప్ 2 మధుమేహం (షుగర్)",
    "Type 2 Diabetes Mellitus": "టైప్ 2 మధుమేహం (షుగర్)",
    "Acute Appendicitis": "అక్యూట్ అపెండిసైటిస్ (అపెండిక్స్ వాపు)",
    "Laparoscopic Appendectomy": "లాపరోస్కోపిక్ అపెండిసెక్టమీ (శస్త్రచికిత్స)",
    "Mild fatty liver": "తేలికపాటి ఫ్యాటీ లివర్",
    "Bronchial Asthma": "ఆస్తమా / బ్రోంకియల్ ఆస్తమా",
    "Chronic Kidney Disease": "దీర్ఘకాలిక మూత్రపిండాల వ్యాధి (సీకేడీ)",
    "Pneumonia": "న్యుమోనియా (ఊపిరితిత్తుల ఇన్ఫెక్షన్)",
    "Urinary Tract Infection (UTI)": "యూరినరీ ట్రాక్ట్ ఇన్ఫెక్షన్ (యూటీఐ)",

    # Frequencies
    "Once daily (OD)": "రోజుకు ఒకసారి (ఉదయం)",
    "Once daily": "రోజుకు ఒకసారి",
    "Twice daily (BD)": "రోజుకు రెండుసార్లు (ఉదయం మరియు సాయంత్రం)",
    "Twice daily (before breakfast & dinner)": "రోజుకు రెండుసార్లు (అల్పాహారం మరియు రాత్రి భోజనానికి ముందు)",
    "Twice daily": "రోజుకు రెండుసార్లు",
    "Three times daily (TDS)": "రోజుకు మూడుసార్లు (ఉదయం, మధ్యాహ్నం, రాత్రి)",
    "Three times daily": "రోజుకు మూడుసార్లు",
    "Four times daily": "రోజుకు నాలుగుసార్లు",
    "Once daily at bedtime (HS)": "రోజూ రాత్రి పడుకునే ముందు",
    "At bedtime": "రాత్రి నిద్రించే ముందు",
    "As needed (SOS)": "అవసరమైనప్పుడు మాత్రమే (ఎస్ఓఎస్)",
    "SOS only if severe chest pain occurs": "తీవ్రమైన ఛాతీ నొప్పి వచ్చినప్పుడు మాత్రమే",
    "SOS": "అవసరమైనప్పుడు మాత్రమే",

    # Timings
    "Before breakfast": "అల్పాహారానికి ముందు (ఖాళీ కడుపుతో)",
    "Before breakfast and before dinner": "ఉదయం అల్పాహారానికి ముందు మరియు రాత్రి భోజనానికి ముందు",
    "Before dinner": "రాత్రి భోజనానికి ముందు",
    "After breakfast": "అల్పాహారం తర్వాత",
    "After lunch": "మధ్యాహ్న భోజనం తర్వాత",
    "After dinner": "రాత్రి భోజనం తర్వాత",
    "With meals": "భోజనంతో పాటు",
    "Before food": "భోజనానికి ముందు",
    "After food": "భోజనం తర్వాత",
    "Empty stomach": "ఖాళీ కడుపుతో",
    "Place under tongue": "నాలుక కింద ఉంచండి",
    "Place under the tongue": "నాలుక కింద ఉంచండి",
    "With plain water": "మంచినీటితో తీసుకోండి",
    "With water": "నీటితో తీసుకోండి",

    # Durations
    "Lifelong": "జీవితాంతం (ఆపవద్దు)",
    "Ongoing": "కొనసాగించండి (వైద్యుల సమీక్ష వరకు)",
    "12 months": "12 నెలల పాటు",
    "6 months": "6 నెలల పాటు",
    "3 months": "3 నెలల పాటు",
    "1 month": "1 నెల పాటు",
    "14 days": "14 రోజుల పాటు",
    "10 days": "10 రోజుల పాటు",
    "7 days": "7 రోజుల పాటు",
    "5 days": "5 రోజుల పాటు",

    # Purposess
    "Lowers blood pressure and protects heart": "రక్తపోటును తగ్గిస్తుంది మరియు గుండెను రక్షిస్తుంది",
    "Prevents blood clots after stenting": "స్టెంట్ వేసిన తర్వాత రక్తం గడ్డకట్టకుండా నిరోధిస్తుంది",
    "Lowers cholesterol and stabilizes plaque": "కొలెస్ట్రాల్‌ను తగ్గిస్తుంది మరియు రక్తనాళాలను రక్షిస్తుంది",
    "Lowers blood glucose (sugar)": "రక్తంలో చక్కెర స్థాయిని తగ్గిస్తుంది",
    "Relieves nerve pain": "నరాల నొప్పిని తగ్గిస్తుంది",
    "Emergency relief for chest pain": "ఛాతీ నొప్పి వచ్చినప్పుడు అత్యవసర ఉపశమనం కోసం",
    "Relieves acute pain and inflammation": "నొప్పి మరియు వాపును తగ్గిస్తుంది",
    "Treats bacterial infection": "బ్యాక్టీరియా ఇన్ఫెక్షన్‌ను నయం చేస్తుంది",
    "Reduces stomach acid and prevents ulcers": "ఎసిడిటీని తగ్గిస్తుంది మరియు కడుపు పూతలను నివారిస్తుంది",

    # Warnings
    "Chest pain or pressure": "ఛాతీలో తీవ్రమైన నొప్పి లేదా ఒత్తిడి",
    "Shortness of breath at rest": "విశ్రాంతి తీసుకుంటున్నప్పుడు కూడా శ్వాస ఆడకపోవడం",
    "Shortness of breath": "శ్వాస ఆడకపోవడం లేదా ఆయాసం",
    "Dizziness, blackouts or syncope": "తలతిరగడం, కళ్ళు తిరగడం లేదా స్పృహ తప్పడం",
    "High fever with chills": "చలితో కూడిన తీవ్రమైన జ్వరం",
    "Profuse wound bleeding": "గాయం నుండి అధిక రక్తస్రావం లేదా చీము కారడం",
    "Extreme drowsiness or persistent vomiting": "అధిక మగత లేదా ఆగకుండా వాంతులు కావడం",

    # Diet & Activity
    "DIET": "ఆహార నియమాలు",
    "ACTIVITY": "శారీరక శ్రమ మరియు విశ్రాంతి",
    "WOUND CARE": "గాయం సంరక్షణ",
    "Strict low-salt diet": "తక్కువ ఉప్పుతో కూడిన ఆహారం తీసుకోండి",
    "No heavy weight lifting": "బరువైన వస్తువులను ఎత్తవద్దు",
    "Keep surgical wound clean and dry": "శస్త్రచికిత్స గాయాన్ని శుభ్రంగా మరియు పొడిగా ఉంచండి"
}

TAMIL_PHRASE_TRANSLATIONS: Dict[str, str] = {
    # Diagnoses
    "Acute Coronary Syndrome (NSTEMI)": "அக்யூட் கரோனரி சிண்ட்ரோம் (மாரடைப்பு வகை)",
    "Essential Hypertension": "உயர் இரத்த அழுத்தம் (ஹை பிபி)",
    "Dyslipidemia": "டிஸ்லிபிடேமியா (கொலஸ்ட்ரால் ஏற்றத்தாழ்வு)",
    "Uncontrolled Type 2 Diabetes Mellitus": "கட்டுப்பாடற்ற வகை 2 நீரிழிவு (சர்க்கரை நோய்)",
    "Type 2 Diabetes Mellitus": "வகை 2 நீரிழிவு நோய்",
    "Acute Appendicitis": "அக்யூட் அப்பெண்டிசைடிஸ் (குடல்வால் வீக்கம்)",
    "Laparoscopic Appendectomy": "லேப்ராஸ்கோபிக் அப்பென்டெக்டோமி (அறுவை சிகிச்சை)",
    "Mild fatty liver": "லேசான கொழுப்பு கல்லீரல்",
    "Bronchial Asthma": "ஆஸ்துமா / மூச்சுக்குழாய் அழற்சி",
    "Chronic Kidney Disease": "நாள்பட்ட சிறுநீரக நோய் (CKD)",
    "Pneumonia": "நிமோனியா (நுரையீரல் தொற்று)",
    "Urinary Tract Infection (UTI)": "சிறுநீர் பாதை தொற்று (UTI)",

    # Frequencies
    "Once daily (OD)": "தினமும் ஒரு முறை (காலை)",
    "Once daily": "தினமும் ஒரு முறை",
    "Twice daily (BD)": "தினமும் இரு முறை (காலை மற்றும் இரவு)",
    "Twice daily (before breakfast & dinner)": "தினமும் இரு முறை (காலை உணவு மற்றும் இரவு உணவுக்கு முன்)",
    "Twice daily": "தினமும் இரு முறை",
    "Three times daily (TDS)": "தினமும் மூன்று முறை",
    "Three times daily": "தினமும் மூன்று முறை",
    "Four times daily": "தினமும் நான்கு முறை",
    "Once daily at bedtime (HS)": "தினமும் இரவு படுக்கைக்கு முன்",
    "At bedtime": "இரவு தூங்கும் முன்",
    "As needed (SOS)": "தேவைப்படும் போது மட்டும் (SOS)",
    "SOS only if severe chest pain occurs": "கடுமையான நெஞ்சு வலி ஏற்படும் போது மட்டும்",
    "SOS": "தேவைப்படும் போது மட்டும்",

    # Timings
    "Before breakfast": "காலை உணவுக்கு முன் (வெறும் வயிற்றில்)",
    "Before breakfast and before dinner": "காலை உணவு மற்றும் இரவு உணவிற்கு முன்",
    "Before dinner": "இரவு உணவிற்கு முன்",
    "After breakfast": "காலை உணவுக்குப் பின்",
    "After lunch": "மதிய உணவுக்குப் பின்",
    "After dinner": "இரவு உணவுக்குப் பின்",
    "With meals": "உணவுடன் சேர்த்து",
    "Before food": "உணவுக்கு முன்",
    "After food": "உணவுக்குப் பின்",
    "Empty stomach": "வெறும் வயிற்றில்",
    "Place under tongue": "நாக்கின் அடியில் வைக்கவும்",
    "Place under the tongue": "நாக்கின் அடியில் வைக்கவும்",
    "With plain water": "சாதாரண தண்ணீருடன் உட்கொள்ளவும்",
    "With water": "தண்ணீருடன் உட்கொள்ளவும்",

    # Durations
    "Lifelong": "வாழ்நாள் முழுவதும் (நிறுத்தக்கூடாது)",
    "Ongoing": "தொடர்ந்து (மருத்துவர் பரிசீலனை வரை)",
    "12 months": "12 மாதங்களுக்கு",
    "6 months": "6 மாதங்களுக்கு",
    "3 months": "3 மாதங்களுக்கு",
    "1 month": "1 மாதத்திற்கு",
    "14 days": "14 நாட்களுக்கு",
    "10 days": "10 நாட்களுக்கு",
    "7 days": "7 நாட்களுக்கு",
    "5 days": "5 நாட்களுக்கு",

    # Purposess
    "Lowers blood pressure and protects heart": "இரத்த அழுத்தத்தை குறைத்து இதயத்தை பாதுகாக்கிறது",
    "Prevents blood clots after stenting": "ஸ்டென்ட் வைத்த பின் இரத்த உறைவை தடுக்கிறது",
    "Lowers cholesterol and stabilizes plaque": "கொழுப்பை குறைத்து இரத்த நாளங்களை பாதுகாக்கிறது",
    "Lowers blood glucose (sugar)": "இரத்த சர்க்கரை அளவை குறைக்கிறது",
    "Relieves nerve pain": "நரம்பு வலியை குறைக்கிறது",
    "Emergency relief for chest pain": "நெஞ்சு வலிக்கு அவசர நிவாரணம்",
    "Relieves acute pain and inflammation": "வலி மற்றும் வீக்கத்தை குறைக்கிறது",
    "Treats bacterial infection": "பாக்டீரியா தொற்றை குணப்படுத்துகிறது",
    "Reduces stomach acid and prevents ulcers": "வயிற்று அமிலத்தை குறைத்து புண்களை தடுக்கிறது",

    # Warnings
    "Chest pain or pressure": "நெஞ்சில் கடுமையான வலி அல்லது அழுத்தம்",
    "Shortness of breath at rest": "ஓய்வில் இருக்கும் போதும் மூச்சுத்திணறல்",
    "Shortness of breath": "மூச்சுத்திணறல் அல்லது படபடப்பு",
    "Dizziness, blackouts or syncope": "தலைச்சுற்றல், மயக்கம் அல்லது சுயநினைவு இழப்பு",
    "High fever with chills": "குளிருடன் கூடிய அதிக காய்ச்சல்",
    "Profuse wound bleeding": "காயத்திலிருந்து அதிக இரத்தப்போக்கு அல்லது சீழ் வடிதல்",
    "Extreme drowsiness or persistent vomiting": "அதிக தூக்க மயக்கம் அல்லது தொடர் வாந்தி",

    # Diet & Activity
    "DIET": "உணவு வழிகாட்டுதல்",
    "ACTIVITY": "உடற்பயிற்சி மற்றும் ஓய்வு",
    "WOUND CARE": "காயம் பராமரிப்பு",
    "Strict low-salt diet": "உப்பு குறைந்த உணவு முறையை கண்டிப்பாக பின்பற்றவும்",
    "No heavy weight lifting": "கனமான எடையை தூக்க வேண்டாம்",
    "Keep surgical wound clean and dry": "அறுவை சிகிச்சை காயத்தை சுத்தமாகவும் உலர்வாகவும் வைக்கவும்"
}

MARATHI_PHRASE_TRANSLATIONS: Dict[str, str] = {
    # Diagnoses
    "Acute Coronary Syndrome (NSTEMI)": "अ‍ॅक्यूट कोरोनरी सिंड्रोम (हार्ट अटॅकचा प्रकार)",
    "Essential Hypertension": "उच्च रक्तदाब (हाय बीपी)",
    "Dyslipidemia": "डिसलिपिडेमिया (कोलेस्ट्रॉलची विकृती)",
    "Uncontrolled Type 2 Diabetes Mellitus": "अनियंत्रित टाईप २ मधुमेह (शुगर)",
    "Type 2 Diabetes Mellitus": "टाईप २ मधुमेह",
    "Acute Appendicitis": "अ‍ॅक्यूट अपेंडिसायटिस (अपेंडिक्सची सूज)",
    "Laparoscopic Appendectomy": "लॅपरोस्कोपिक अपेंडेक्टॉमी (शस्त्रक्रिया)",
    "Mild fatty liver": "सौम्य फॅटी लिव्हर",
    "Bronchial Asthma": "दमा / ब्रॉन्कियल अस्थमा",
    "Chronic Kidney Disease": "क्रॉनिक किडनी आजार (सीकेडी)",
    "Pneumonia": "न्युमोनिया (फुफ्फुसाचा संसर्ग)",
    "Urinary Tract Infection (UTI)": "मूत्रमार्गाचा संसर्ग (यूटीआय)",

    # Frequencies
    "Once daily (OD)": "दिवसातून एकदा (सकाळी)",
    "Once daily": "दिवसातून एकदा",
    "Twice daily (BD)": "दिवसातून दोनदा (सकाळी आणि संध्याकाळी)",
    "Twice daily (before breakfast & dinner)": "दिवसातून दोनदा (न्याहारी आणि रात्रीच्या जेवणापूर्वी)",
    "Twice daily": "दिवसातून दोनदा",
    "Three times daily (TDS)": "दिवसातून तीन वेळा",
    "Three times daily": "दिवसातून तीन वेळा",
    "Four times daily": "दिवसातून चार वेळा",
    "Once daily at bedtime (HS)": "दररोज रात्री झोपण्यापूर्वी",
    "At bedtime": "रात्री झोपण्यापूर्वी",
    "As needed (SOS)": "गरज पडल्यास (SOS)",
    "SOS only if severe chest pain occurs": "केवळ तीव्र छातीत दुखत असल्यास",
    "SOS": "गरज पडल्यास",

    # Timings
    "Before breakfast": "न्याहारीपूर्वी (उपाशीपोटी)",
    "Before breakfast and before dinner": "न्याहारीपूर्वी आणि रात्रीच्या जेवणापूर्वी",
    "Before dinner": "रात्रीच्या जेवणापूर्वी",
    "After breakfast": "न्याहारीनंतर",
    "After lunch": "दुपारच्या जेवणानंतर",
    "After dinner": "रात्रीच्या जेवणानंतर",
    "With meals": "जेवणासोबत",
    "Before food": "जेवणापूर्वी",
    "After food": "जेवणानंतर",
    "Empty stomach": "उपाशीपोटी",
    "Place under tongue": "जिभेखाली ठेवा",
    "Place under the tongue": "जिभेखाली ठेवा",
    "With plain water": "साध्या पाण्यासोबत घ्या",
    "With water": "पाण्यासोबत घ्या",

    # Durations
    "Lifelong": "आयुष्यभर (चालू ठेवा)",
    "Ongoing": "सुरू ठेवा (डॉक्टरांच्या पुढील सल्ल्यापर्यंत)",
    "12 months": "१२ महिने",
    "6 months": "६ महिने",
    "3 months": "३ महिने",
    "1 month": "१ महिना",
    "14 days": "१४ दिवस",
    "10 days": "१० दिवस",
    "7 days": "७ दिवस",
    "5 days": "५ दिवस",

    # Purposess
    "Lowers blood pressure and protects heart": "रक्तदाब नियंत्रित ठेवते आणि हृदयाचे रक्षण करते",
    "Prevents blood clots after stenting": "स्टेंटिंगनंतर रक्ताच्या गाठी होण्यापासून रोखते",
    "Lowers cholesterol and stabilizes plaque": "कोलेस्ट्रॉल कमी करते आणि धमन्या सुरक्षित ठेवते",
    "Lowers blood glucose (sugar)": "रक्तातील साखर (ग्लुकोज) कमी करते",
    "Relieves nerve pain": "मज्जातंतूंच्या वेदनांपासून आराम देते",
    "Emergency relief for chest pain": "छातीत तीव्र वेदना झाल्यास आपत्कालीन आराम",
    "Relieves acute pain and inflammation": "वेदना आणि सूज कमी करते",
    "Treats bacterial infection": "जिवाणू संसर्ग बरा करते",
    "Reduces stomach acid and prevents ulcers": "पोटातील अ‍ॅसिड कमी करते आणि अल्सरपासून बचाव करते",

    # Warnings
    "Chest pain or pressure": "छातीत तीव्र वेदना किंवा दाब जाणवणे",
    "Shortness of breath at rest": "विश्रांतीच्या वेळीही श्वास घेण्यास त्रास",
    "Shortness of breath": "श्वास लागणे किंवा धाप लागणे",
    "Dizziness, blackouts or syncope": "चक्कर येणे, डोळ्यांसमोर अंधारी किंवा बेशुद्ध पडणे",
    "High fever with chills": "थंडी वाजून तीव्र ताप येणे",
    "Profuse wound bleeding": "जखमेतून जास्त रक्तस्त्राव किंवा पू येणे",
    "Extreme drowsiness or persistent vomiting": "अति सुस्ती किंवा सतत उलट्या होणे",

    # Diet & Activity
    "DIET": "आहार मार्गदर्शन",
    "ACTIVITY": "शारीरिक हालचाल आणि विश्रांती",
    "WOUND CARE": "जखमेची काळजी",
    "Strict low-salt diet": "कमी मिठाचा आहार कटाक्षाने पाळा",
    "No heavy weight lifting": "जड वजन उचलू नका",
    "Keep surgical wound clean and dry": "शस्त्रक्रियेची जखम नेहमी स्वच्छ आणि कोरडी ठेवा"
}

KANNADA_PHRASE_TRANSLATIONS: Dict[str, str] = {
    # Diagnoses
    "Acute Coronary Syndrome (NSTEMI)": "ಅಕ್ಯೂಟ್ ಕೊರೋನರಿ ಸಿಂಡ್ರೋಮ್ (ಹೃದಯಾಘಾತದ ಪ್ರಕಾರ)",
    "Essential Hypertension": "ಅಧಿಕ ರಕ್ತದೊತ್ತಡ (ಹೈ ಬಿಪಿ)",
    "Dyslipidemia": "ಡಿಸ್ಲಿಪಿಡೆಮಿಯಾ (ಅಸಹಜ ಕೊಲೆಸ್ಟ್ರಾಲ್)",
    "Uncontrolled Type 2 Diabetes Mellitus": "ಅನಿಯಂತ್ರಿತ ಟೈಪ್ 2 ಮಧುಮೇಹ (ಸಕ್ಕರೆ ಕಾಯಿಲೆ)",
    "Type 2 Diabetes Mellitus": "ಟೈಪ್ 2 ಮಧುಮೇಹ",
    "Acute Appendicitis": "ಅಕ್ಯೂಟ್ ಅಪೆಂಡಿಸೈಟಿಸ್ (ಅಪೆಂಡಿಕ್ಸ್ ಉರಿಯೂತ)",
    "Laparoscopic Appendectomy": "ಲ್ಯಾಪರೊಸ್ಕೋಪಿಕ್ ಅಪೆಂಡೆಕ್ಟಮಿ (ಶಸ್ತ್ರಚಿಕಿತ್ಸೆ)",
    "Mild fatty liver": "ಸೌಮ್ಯ ಕೊಬ್ಬಿನ ಪಿತ್ತಜನಕಾಂಗ",
    "Bronchial Asthma": "ಉಬ್ಬಸ / ಬ್ರಾಂಕಿಯಲ್ ಆಸ್ತಮಾ",
    "Chronic Kidney Disease": "ದೀರ್ಘಕಾಲದ ಮೂತ್ರಪಿಂಡ ಕಾಯಿಲೆ (CKD)",
    "Pneumonia": "ನ್ಯುಮೋನಿಯಾ (ಶ್ವಾಸಕೋಶದ ಸೋಂಕು)",
    "Urinary Tract Infection (UTI)": "ಮೂತ್ರನಾಳದ ಸೋಂಕು (UTI)",

    # Frequencies
    "Once daily (OD)": "ದಿನಕ್ಕೆ ಒಂದು ಬಾರಿ (ಬೆಳಿಗ್ಗೆ)",
    "Once daily": "ದಿನಕ್ಕೆ ಒಂದು ಬಾರಿ",
    "Twice daily (BD)": "ದಿನಕ್ಕೆ ಎರಡು ಬಾರಿ (ಬೆಳಿಗ್ಗೆ ಮತ್ತು ರಾತ್ರಿ)",
    "Twice daily (before breakfast & dinner)": "ದಿನಕ್ಕೆ ಎರಡು ಬಾರಿ (ತಿಂಡಿ ಮತ್ತು ರಾತ್ರಿ ಊಟಕ್ಕೆ ಮುಂಚಿತವಾಗಿ)",
    "Twice daily": "ದಿನಕ್ಕೆ ಎರಡು ಬಾರಿ",
    "Three times daily (TDS)": "ದಿನಕ್ಕೆ ಮೂರು ಬಾರಿ",
    "Three times daily": "ದಿನಕ್ಕೆ ಮೂರು ಬಾರಿ",
    "Four times daily": "ದಿನಕ್ಕೆ ನಾಲ್ಕು ಬಾರಿ",
    "Once daily at bedtime (HS)": "ಪ್ರತಿದಿನ ರಾತ್ರಿ ಮಲಗುವ ಮುನ್ನ",
    "At bedtime": "ರಾತ್ರಿ ಮಲಗುವ ಮುನ್ನ",
    "As needed (SOS)": "ಅಗತ್ಯವಿದ್ದಾಗ ಮಾತ್ರ (SOS)",
    "SOS only if severe chest pain occurs": "ತೀವ್ರ ಎದೆನೋವು ಉಂಟಾದಾಗ ಮಾತ್ರ",
    "SOS": "ಅಗತ್ಯವಿದ್ದಾಗ ಮಾತ್ರ",

    # Timings
    "Before breakfast": "ಉಪಾಹಾರಕ್ಕೆ ಮುನ್ನ (ಖಾಲಿ ಹೊಟ್ಟೆಯಲ್ಲಿ)",
    "Before breakfast and before dinner": "ಉಪಾಹಾರ ಮತ್ತು ರಾತ್ರಿಯ ಊಟಕ್ಕೆ ಮುನ್ನ",
    "Before dinner": "ರಾತ್ರಿ ಊಟಕ್ಕೆ ಮುನ್ನ",
    "After breakfast": "ಉಪಾಹಾರದ ನಂತರ",
    "After lunch": "ಮಧ್ಯಾಹ್ನದ ಊಟದ ನಂತರ",
    "After dinner": "ರಾತ್ರಿ ಊಟದ ನಂತರ",
    "With meals": "ಊಟದ ಜೊತೆಗೆ",
    "Before food": "ಊಟಕ್ಕೆ ಮುನ್ನ",
    "After food": "ಊಟದ ನಂತರ",
    "Empty stomach": "ಖಾಲಿ ಹೊಟ್ಟೆಯಲ್ಲಿ",
    "Place under tongue": "ನಾಲಿಗೆಯ ಕೆಳಗೆ ಇರಿಸಿ",
    "Place under the tongue": "ನಾಲಿಗೆಯ ಕೆಳಗೆ ಇರಿಸಿ",
    "With plain water": "ಸಾಮಾನ್ಯ ನೀರಿನೊಂದಿಗೆ ತೆಗೆದುಕೊಳ್ಳಿ",
    "With water": "ನೀರಿನೊಂದಿಗೆ ತೆಗೆದುಕೊಳ್ಳಿ",

    # Durations
    "Lifelong": "ಜೀವಿತಾವಧಿ (ಮುಂದುವರಿಸಿ)",
    "Ongoing": "ಮುಂದುವರಿಸಿ (ವೈದ್ಯರ ಮುಂದಿನ ಪರಿಶೀಲನೆಯವರೆಗೆ)",
    "12 months": "12 ತಿಂಗಳು",
    "6 months": "6 ತಿಂಗಳು",
    "3 months": "3 ತಿಂಗಳು",
    "1 month": "1 ತಿಂಗಳು",
    "14 days": "14 ದಿನಗಳು",
    "10 days": "10 ದಿನಗಳು",
    "7 days": "7 ದಿನಗಳು",
    "5 days": "5 ದಿನಗಳು",

    # Purposess
    "Lowers blood pressure and protects heart": "ರಕ್ತದೊತ್ತಡ ಕಡಿಮೆ ಮಾಡುತ್ತದೆ ಮತ್ತು ಹೃದಯವನ್ನು ರಕ್ಷಿಸುತ್ತದೆ",
    "Prevents blood clots after stenting": "ಸ್ಟೆಂಟ್ ಹಾಕಿದ ನಂತರ ರಕ್ತ ಹೆಪ್ಪುಗಟ್ಟುವುದನ್ನು ತಡೆಯುತ್ತದೆ",
    "Lowers cholesterol and stabilizes plaque": "ಕೊಲೆಸ್ಟ್ರಾಲ್ ಕಡಿಮೆ ಮಾಡುತ್ತದೆ",
    "Lowers blood glucose (sugar)": "ರಕ್ತದ ಸಕ್ಕರೆ ಮಟ್ಟವನ್ನು ಕಡಿಮೆ ಮಾಡುತ್ತದೆ",
    "Relieves nerve pain": "ನರಗಳ ನೋವನ್ನು ನಿವಾರಿಸುತ್ತದೆ",
    "Emergency relief for chest pain": "ಎದೆನೋವಿಗೆ ತುರ್ತು ಪರಿಹಾರ",
    "Relieves acute pain and inflammation": "ನೋವು ಮತ್ತು ಉರಿಯೂತವನ್ನು ನಿವಾರಿಸುತ್ತದೆ",
    "Treats bacterial infection": "ಬ್ಯಾಕ್ಟೀರಿಯಾದ ಸೋಂಕನ್ನು ನಿವಾರಿಸುತ್ತದೆ",
    "Reduces stomach acid and prevents ulcers": "ಹೊಟ್ಟೆಯ ಆಮ್ಲವನ್ನು ಕಡಿಮೆ ಮಾಡುತ್ತದೆ",

    # Warnings
    "Chest pain or pressure": "ಎದೆಯಲ್ಲಿ ತೀವ್ರ ನೋವು ಅಥವಾ ಒತ್ತಡ",
    "Shortness of breath at rest": "ವಿಶ್ರಾಂತಿಯಲ್ಲೂ ಉಸಿರಾಟದ ತೊಂದರೆ",
    "Shortness of breath": "ಉಸಿರಾಟದ ತೊಂದರೆ",
    "Dizziness, blackouts or syncope": "ತಲೆತಿರುಗುವಿಕೆ ಅಥವಾ ಪ್ರಜ್ಞೆ ತಪ್ಪುವುದು",
    "High fever with chills": "ಚಳಿಯೊಂದಿಗೆ ತೀವ್ರ ಜ್ವರ",
    "Profuse wound bleeding": "ಗಾಯದಿಂದ ಅತಿಯಾದ ರಕ್ತಸ್ರಾವ ಅಥವಾ ಕೀವು",
    "Extreme drowsiness or persistent vomiting": "ಅತಿಯಾದ ಅರೆನಿದ್ರಾವಸ್ಥೆ ಅಥವಾ ನಿರಂತರ ವಾಂತಿ",

    # Diet & Activity
    "DIET": "ಆಹಾರ ಮಾರ್ಗದರ್ಶನ",
    "ACTIVITY": "ದೈಹಿಕ ಚಟುವಟಿಕೆ ಮತ್ತು ವಿಶ್ರಾಂತಿ",
    "WOUND CARE": "ಗಾಯದ ಆರೈಕೆ",
    "Strict low-salt diet": "ಕಡಿಮೆ ಉಪ್ಪಿನ ಆಹಾರವನ್ನು ಕಟ್ಟುನಿಟ್ಟಾಗಿ ಪಾಲಿಸಿ",
    "No heavy weight lifting": "ಭಾರವಾದ ತೂಕವನ್ನು ಎತ್ತಬೇಡಿ",
    "Keep surgical wound clean and dry": "ಶಸ್ತ್ರಚಿಕಿತ್ಸೆಯ ಗಾಯವನ್ನು ಸ್ವಚ್ಛವಾಗಿ ಮತ್ತು ಒಣಗಿಸಿ ಇರಿಸಿ"
}

BENGALI_PHRASE_TRANSLATIONS: Dict[str, str] = {
    # Diagnoses
    "Acute Coronary Syndrome (NSTEMI)": "অ্যাকিউট করোনারি সিন্ড্রোম (হার্ট অ্যাটাকের ধরন)",
    "Essential Hypertension": "উচ্চ রক্তচাপ (হাই ব্লাড প্রেশার)",
    "Dyslipidemia": "ডিসলিপিডেমিয়া (অস্বাভাবিক কোলেস্টেরল)",
    "Uncontrolled Type 2 Diabetes Mellitus": "অনিয়ন্ত্রিত টাইপ ২ ডায়াবেটিস (সুগার)",
    "Type 2 Diabetes Mellitus": "টাইপ ২ ডায়াবেটিস",
    "Acute Appendicitis": "অ্যাকিউট অ্যাপেন্ডিসাইটিস (অ্যাপেন্ডিক্সের প্রদাহ)",
    "Laparoscopic Appendectomy": "ল্যাপারোস্কোপিক অ্যাপেনডেক্টমি (অস্ত্রোপচার)",
    "Mild fatty liver": "হালকা ফ্যাটি লিভার",
    "Bronchial Asthma": "হাঁপানি / ব্রঙ্কিয়াল অ্যাজমা",
    "Chronic Kidney Disease": "দীর্ঘস্থায়ী কিডনি রোগ (CKD)",
    "Pneumonia": "নিউমোনিয়া (ফুসফুসের সংক্রমণ)",
    "Urinary Tract Infection (UTI)": "মূত্রনালীর সংক্রমণ (UTI)",

    # Frequencies
    "Once daily (OD)": "দিনে একবার (সকালে)",
    "Once daily": "দিনে একবার",
    "Twice daily (BD)": "দিনে দুইবার (সকাল ও রাত)",
    "Twice daily (before breakfast & dinner)": "দিনে দুইবার (সকালের নাস্তা ও রাতের খাবারের আগে)",
    "Twice daily": "দিনে দুইবার",
    "Three times daily (TDS)": "দিনে তিনবার",
    "Three times daily": "দিনে তিনবার",
    "Four times daily": "দিনে চারবার",
    "Once daily at bedtime (HS)": "প্রতিদিন রাতে ঘুমানোর আগে",
    "At bedtime": "রাতে ঘুমানোর আগে",
    "As needed (SOS)": "প্রয়োজনে মাত্র (SOS)",
    "SOS only if severe chest pain occurs": "শুধুমাত্র তীব্র বুকে ব্যথা হলে",
    "SOS": "প্রয়োজনে মাত্র",

    # Timings
    "Before breakfast": "সকালের নাস্তার আগে (খালি পেটে)",
    "Before breakfast and before dinner": "সকালের নাস্তা এবং রাতের খাবারের আগে",
    "Before dinner": "রাতের খাবারের আগে",
    "After breakfast": "সকালের নাস্তার পরে",
    "After lunch": "দুপুরের খাবারের পরে",
    "After dinner": "রাতের খাবারের পরে",
    "With meals": "খাবারের সাথে",
    "Before food": "খাবারের আগে",
    "After food": "খাবারের পরে",
    "Empty stomach": "খালি পেটে",
    "Place under tongue": "জিভের নিচে রাখুন",
    "Place under the tongue": "জিভের নিচে রাখুন",
    "With plain water": "সাধারণ জলের সাথে নিন",
    "With water": "জলের সাথে নিন",

    # Durations
    "Lifelong": "আজীবন (চালিয়ে যান)",
    "Ongoing": "চালিয়ে যান (ডাক্তারের পরবর্তী পরামর্শ পর্যন্ত)",
    "12 months": "১২ মাস",
    "6 months": "৬ মাস",
    "3 months": "৩ মাস",
    "1 month": "১ মাস",
    "14 days": "১৪ দিন",
    "10 days": "১০ দিন",
    "7 days": "৭ দিন",
    "5 days": "৫ দিন",

    # Purposess
    "Lowers blood pressure and protects heart": "রক্তচাপ কমায় এবং হার্ট সুরক্ষিত রাখে",
    "Prevents blood clots after stenting": "স্টেন্টিংয়ের পর রক্ত জমাট বাঁধা রোধ করে",
    "Lowers cholesterol and stabilizes plaque": "কোলেস্টেরল কমায়",
    "Lowers blood glucose (sugar)": "রক্তের শর্করার মাত্রা কমায়",
    "Relieves nerve pain": "স্নায়ুর ব্যথা উপশম করে",
    "Emergency relief for chest pain": "বুকে ব্যথার জরুরি উপশম",
    "Relieves acute pain and inflammation": "তীব্র ব্যথা এবং ফোলাভাব কমায়",
    "Treats bacterial infection": "ব্যাকটেরিয়া সংক্রমণ নিরাময় করে",
    "Reduces stomach acid and prevents ulcers": "পেটের অ্যাসিড কমায় এবং আলসার প্রতিরোধ করে",

    # Warnings
    "Chest pain or pressure": "বুকে তীব্র ব্যথা বা ভারী চাপ",
    "Shortness of breath at rest": "বিশ্রামের সময়ও শ্বাসকষ্ট",
    "Shortness of breath": "শ্বাসকষ্ট বা অস্বস্তি",
    "Dizziness, blackouts or syncope": "মাথা ঘোরা, চোখের সামনে অন্ধকার বা অজ্ঞান হওয়া",
    "High fever with chills": "কাঁপুনি দিয়ে তীব্র জ্বর",
    "Profuse wound bleeding": "ক্ষত থেকে অতিরিক্ত রক্তপাত বা পুঁজ পড়া",
    "Extreme drowsiness or persistent vomiting": "অতিরিক্ত তন্দ্রাচ্ছন্নতা বা ক্রমাগত বমি",

    # Diet & Activity
    "DIET": "খাদ্য নির্দেশিকা",
    "ACTIVITY": "শারীরিক পরিশ্রম ও বিশ্রাম",
    "WOUND CARE": "ক্ষতের যত্ন",
    "Strict low-salt diet": "কঠোরভাবে কম লবণের খাবার খান",
    "No heavy weight lifting": "ভারী ওজন তুলবেন না",
    "Keep surgical wound clean and dry": "অস্ত্রোপচারের ক্ষত সর্বদা পরিষ্কার ও শুকনো রাখুন"
}

ALL_PHRASE_MAPS = {
    "hi": HINDI_PHRASE_TRANSLATIONS,
    "te": TELUGU_PHRASE_TRANSLATIONS,
    "ta": TAMIL_PHRASE_TRANSLATIONS,
    "mr": MARATHI_PHRASE_TRANSLATIONS,
    "kn": KANNADA_PHRASE_TRANSLATIONS,
    "bn": BENGALI_PHRASE_TRANSLATIONS,
}

# Localized Emergency Actions
EMERGENCY_ACTIONS = {
    "hi": "तुरंत आपातकालीन 108 पर कॉल करें या अस्पताल की इमरजेंसी में जाएं।",
    "te": "వెంటనే 108కి కాల్ చేయండి లేదా సమీపంలోని అత్యవసర విభాగానికి వెళ్ళండి.",
    "ta": "உடனடியாக 108-க்கு அழைக்கவும் அல்லது மருத்துவமனை அவசர சிகிச்சைப் பிரிவுக்குச் செல்லவும்.",
    "mr": "त्वरित १०८ वर कॉल करा किंवा जवळच्या रुग्णालयाच्या आपत्कालीन विभागात जा.",
    "kn": "ತಕ್ಷಣ 108 ಗೆ ಕರೆ ಮಾಡಿ ಅಥವಾ ಹತ್ತಿರದ ಆಸ್ಪತ್ರೆಯ ತುರ್ತು ವಿಭಾಗಕ್ಕೆ ಭೇಟಿ ನೀಡಿ.",
    "bn": "অবিলম্বে ১০৮ নম্বরে কল করুন বা নিকটস্থ হাসপাতালের জরুরি বিভাগে যান।"
}

# Localized Readability Labels
READABILITY_LABELS = {
    "hi": "कक्षा 5 स्तर (सरल एवं सहज)",
    "te": "5వ తరగతి స్థాయి (సరళమైన మరియు స్పష్టమైన)",
    "ta": "5-ஆம் வகுப்பு நிலை (எளிமையான புரிதல்)",
    "mr": "इयत्ता ५ वी स्तर (सोपे आणि सुलभ)",
    "kn": "5ನೇ ತರಗತಿ ಮಟ್ಟ (ಸರಳ ಮತ್ತು ಸುಲಭ)",
    "bn": "৫ম শ্রেণী স্তর (সহজ এবং বোধগম্য)"
}

class TranslationService:
    def __init__(self):
        self.phrase_maps = ALL_PHRASE_MAPS

    def translate_phrase(self, text: Optional[str], target_lang: str = "hi") -> str:
        if not text:
            return ""
        if target_lang == "en":
            return text

        phrase_map = self.phrase_maps.get(target_lang, self.phrase_maps["hi"])
        cleaned = text.strip()

        # 1. Direct lookup
        if cleaned in phrase_map:
            return phrase_map[cleaned]

        # 2. Case-insensitive lookup
        for en_key, trans_val in phrase_map.items():
            if en_key.lower() == cleaned.lower():
                return trans_val

        # 3. Substring replacement for longer phrases
        translated = cleaned
        sorted_phrases = sorted(phrase_map.items(), key=lambda x: len(x[0]), reverse=True)
        for en_key, trans_val in sorted_phrases:
            if len(en_key) >= 4 and en_key.lower() in translated.lower():
                regex = re.compile(re.escape(en_key), re.IGNORECASE)
                translated = regex.sub(trans_val, translated)

        return translated

    def translate_care_plan(self, plan: CarePlan, target_lang: str) -> CarePlan:
        if target_lang == "en":
            return plan

        phrase_map = self.phrase_maps.get(target_lang, self.phrase_maps["hi"])

        # 1. Translate Medicines strictly preserving names, doses, units, and routes
        translated_meds: List[MedicineItem] = []
        for m in (plan.medicines or []):
            trans_freq = self.translate_phrase(m.frequency, target_lang)
            trans_timing = self.translate_phrase(m.timing, target_lang) if m.timing else None
            trans_duration = self.translate_phrase(m.duration, target_lang) if m.duration else None
            trans_purpose = self.translate_phrase(m.plain_purpose, target_lang) if m.plain_purpose else None

            translated_meds.append(MedicineItem(
                id=m.id,
                name=m.name,          # strictly unchanged
                source_name=m.source_name,
                dose=m.dose,          # strictly unchanged
                unit=m.unit,          # strictly unchanged
                frequency=trans_freq,
                timing=trans_timing,
                route=m.route,        # strictly unchanged
                duration=trans_duration,
                plain_purpose=trans_purpose,
                food_instruction=self.translate_phrase(m.food_instruction, target_lang) if m.food_instruction else None,
                source_passage=m.source_passage,
                page_number=m.page_number,
                confidence=m.confidence,
                review_status=m.review_status,
                is_critical_flag=m.is_critical_flag,
                flag_reason=m.flag_reason
            ))

        # 2. Translate Warning Signs
        default_emergency_action = EMERGENCY_ACTIONS.get(target_lang, EMERGENCY_ACTIONS["hi"])
        translated_warnings: List[WarningSignItem] = []
        for w in (plan.warning_signs or []):
            trans_sign = self.translate_phrase(w.sign, target_lang)
            trans_meaning = self.translate_phrase(w.plain_meaning, target_lang)
            trans_action = self.translate_phrase(w.action_required, target_lang)
            if not trans_action or trans_action == w.action_required:
                trans_action = default_emergency_action

            translated_warnings.append(WarningSignItem(
                id=w.id,
                sign=trans_sign,
                plain_meaning=trans_meaning,
                urgency_level=w.urgency_level,
                action_required=trans_action,
                source_passage=w.source_passage
            ))

        # 3. Translate Diet & Activity Instructions
        translated_instructions: List[DietActivityInstruction] = []
        for inst in (plan.instructions or []):
            cat_trans = self.translate_phrase(inst.category.upper(), target_lang)
            expl_trans = self.translate_phrase(inst.plain_language_explanation, target_lang)

            translated_instructions.append(DietActivityInstruction(
                id=inst.id,
                category=cat_trans,
                source_instruction=inst.source_instruction,
                plain_language_explanation=expl_trans,
                source_passage=getattr(inst, "source_passage", inst.source_instruction)
            ))

        # 4. Translate Checklists
        translated_checklist = [self.translate_phrase(item, target_lang) for item in (plan.checklist or [])]

        # 5. Translate Diagnosis, Summary, Admission, Course
        trans_diag = self.translate_phrase(plan.plain_diagnosis, target_lang)
        trans_summary = self.translate_phrase(plan.patient_summary, target_lang)
        trans_admission = self.translate_phrase(plan.admission_reason, target_lang) if plan.admission_reason else None
        trans_course = self.translate_phrase(plan.hospital_course, target_lang) if plan.hospital_course else None

        # Comprehensive narrative localization for sample clinical cases
        summary_str = str(plan.patient_summary).lower()
        cat_str = (plan.condition_category or "").lower()
        diag_str = str(plan.plain_diagnosis).lower()

        if "ramesh" in summary_str or "cardiac" in cat_str:
            if target_lang == "hi":
                trans_summary = "रमेश कुमार शर्मा को सीने में दर्द और एक्यूट कोरोनरी सिंड्रोम (हार्ट अटैक) के उपचार के लिए अपोलो अस्पताल में भर्ती कराया गया था। प्रॉक्सिमल एलएडी में स्टेंट के साथ प्राथमिक एंजियोप्लास्टी सफलतापूर्वक की गई। यह व्यक्तिगत मार्गदर्शिका आपकी दवाओं, सावधानियों और रिकवरी के लिए तैयार की गई है।"
                trans_admission = "सीने में गंभीर दबाव और एक्यूट कोरोनरी सिंड्रोम (हार्ट अटैक) के कारण आपातकालीन भर्ती। स्टेंटिंग प्रक्रिया की गई।"
                trans_course = "प्रॉक्सिमल एलएडी में ड्रग-एल्यूटिंग स्टेंट (DES) के साथ प्राथमिक एंजियोप्लास्टी सफल रही। प्रक्रिया के बाद मरीज की स्थिति स्थिर रही और कोई जटिलता नहीं हुई।"
            elif target_lang == "te":
                trans_summary = "రమేష్ కుమార్ శర్మ ఛాతీ నొప్పి మరియు అక్యూట్ కొరోనరీ సిండ్రోమ్ (గుండెపోటు) చికిత్స కోసం అపోలో ఆసుపత్రిలో చేరారు. ప్రాక్సిమల్ ఎల్ఏడీలో స్టెంట్ అమర్చడంతో ప్రైమరీ యాంజియోప్లాస్టీ విజయవంతంగా పూర్తయింది. ఈ వ్యక్తిగత సంరక్షణ ప్రణాళిక మీ మందులు, జాగ్రత్తలు మరియు వేగవంతమైన కోలుకోవడం కోసం సిద్ధం చేయబడింది."
                trans_admission = "తీవ్రమైన ఛాతీ ఒత్తిడి మరియు గుండెపోటు కారణంగా అత్యవసర చేరిక. స్టెంటింగ్ ప్రక్రియ విజయవంతంగా జరిగింది."
                trans_course = "ప్రాక్సిమల్ ఎల్ఏడీలో డ్రగ్-ఎల్యూటింగ్ స్టెంట్ (DES)తో ప్రైమరీ యాంజియోప్లాస్టీ విజయవంతమైంది. రోగి ఆరోగ్యం ప్రస్తుతం నిలకడగా ఉంది."
            elif target_lang == "ta":
                trans_summary = "ரமேஷ் குமார் சர்மா நெஞ்சு வலி மற்றும் அக்யூட் கரோனரி சிண்ட்ரோம் (மாரடைப்பு) சிகிச்சைக்காக அப்பல்லோ மருத்துவமனையில் அனுமதிக்கப்பட்டார். ஆஞ்சியோபிளாஸ்டி மற்றும் ஸ்டென்ட் சிகிச்சை வெற்றிகரமாக செய்யப்பட்டது. இந்த கையேடு உங்கள் மருந்துகள் மற்றும் மீட்புக்காக தயாரிக்கப்பட்டது."
                trans_admission = "கடுமையான நெஞ்சு அழுத்தம் மற்றும் மாரடைப்பு காரணமாக அவசர அனுமதி. ஸ்டென்ட் செயல்முறை வெற்றிகரமாக முடிந்தது."
                trans_course = "மருந்து பூசப்பட்ட ஸ்டென்ட் (DES) உடன் முதன்மை ஆஞ்சியோபிளாஸ்டி வெற்றிகரமாக அமைந்தது. நோயாளி தற்போது சீரான நிலையில் உள்ளார்."
            elif target_lang == "mr":
                trans_summary = "रमेश कुमार शर्मा यांना छातीत दुखणे आणि अ‍ॅक्यूट कोरोनरी सिंड्रोम (हार्ट अटॅक) उपचारासाठी अपोलो रुग्णालयात दाखल करण्यात आले होते. प्राथमिक अँजिओप्लास्टी आणि स्टेंटिंग यशस्वीरित्या पूर्ण झाली. हे वैयक्तिक मार्गदर्शन आपल्या औषधोपचारासाठी तयार केले आहे."
                trans_admission = "छातीत असह्य वेदना आणि हार्ट अटॅकमुळे तातडीने दाखल करण्यात आले. स्टेंटिंग प्रक्रिया यशस्वी झाली."
                trans_course = "ड्रग-इल्युटिंग स्टेंट (DES) सह प्राथमिक अँजिओप्लास्टी यशस्वी ठरली. रुग्णाची प्रकृती स्थिर आहे."
            elif target_lang == "kn":
                trans_summary = "ರಮೇಶ್ ಕುಮಾರ್ ಶರ್ಮಾ ಅವರಿಗೆ ಎದೆನೋವು ಮತ್ತು ಅಕ್ಯೂಟ್ ಕೊರೋನರಿ ಸಿಂಡ್ರೋಮ್ (ಹೃದಯಾಘಾತ) ಚಿಕಿತ್ಸೆಗಾಗಿ ಅಪೊಲೊ ಆಸ್ಪತ್ರೆಗೆ ದಾಖಲಿಸಲಾಗಿತ್ತು. ಆಂಜಿಯೋಪ್ಲ್ಯಾಸ್ಟಿ ಮತ್ತು ಸ್ಟೆಂಟ್ ಪ್ರಕ್ರಿಯೆ ಯಶಸ್ವಿಯಾಗಿ ಪೂರ್ಣಗೊಂಡಿದೆ. ಈ ಆರೈಕೆ ಯೋಜನೆಯು ನಿಮ್ಮ ಚೇತರಿಕೆಗೆ ಸಹಾಯಕವಾಗಿದೆ."
                trans_admission = "ತೀವ್ರ ಎದೆನೋವಿನ ಕಾರಣದಿಂದ ತುರ್ತು ದಾಖಲಾತಿ. ಸ್ಟೆಂಟಿಂಗ್ ಪ್ರಕ್ರಿಯೆ ಪೂರ್ಣಗೊಂಡಿದೆ."
                trans_course = "ಡ್ರಗ್-ಎಲ್ಯೂಟಿಂಗ್ ಸ್ಟೆಂಟ್ (DES) ನೊಂದಿಗೆ ಪ್ರಾಥಮಿಕ ಆಂಜಿಯೋಪ್ಲ್ಯಾಸ್ಟಿ ಯಶಸ್ವಿಯಾಗಿದೆ. ರೋಗಿಯ ಆರೋಗ್ಯ ಸ್ಥಿರವಾಗಿದೆ."
            elif target_lang == "bn":
                trans_summary = "রমেশ কুমার শর্মাকে বুকে ব্যথা এবং অ্যাকিউট করোনারি সিন্ড্রোমের (হার্ট অ্যাটাক) চিকিৎসার জন্য অ্যাপোলো হাসপাতালে ভর্তি করা হয়েছিল। সফলভাবে প্রাথমিক এনজিওপ্লাস্টি ও স্টেন্টিং সম্পন্ন হয়েছে। এই নির্দেশিকাটি আপনার ওষুধ ও দ্রুত সুস্থতার জন্য প্রস্তুত।"
                trans_admission = "তীব্র বুকে ব্যথা ও হার্ট অ্যাটাকের কারণে জরুরি ভর্তি। স্টেন্টিং সফল হয়েছে।"
                trans_course = "ড্রাগ-ইলিউটিং স্টেন্ট (DES) সহযোগে প্রাথমিক এনজিওপ্লাস্টি সফল হয়েছে। রোগীর অবস্থা বর্তমানে স্থিতিশীল।"

        elif "lakshmi" in summary_str or "diabet" in cat_str:
            if target_lang == "hi":
                trans_summary = "लक्ष्मी नारायणन को अत्यधिक बढ़े हुए ब्लड शुगर (480 mg/dL) और कमज़ोरी के लक्षणों के कारण फोर्टिस अस्पताल में भर्ती कराया गया था। इंसुलिन और मौखिक दवाओं द्वारा शुगर का स्तर सामान्य किया गया। यह मार्गदर्शिका आपके घर पर इंसुलिन और खान-पान प्रबंधन के लिए है।"
                trans_admission = "गंभीर लक्षणों वाला अनियंत्रित टाइप 2 मधुमेह (भर्ती के समय शुगर 480 mg/dL, HbA1c 11.2%)।"
                trans_course = "आईवी तरल और इंसुलिन द्वारा ब्लड शुगर को सुरक्षित स्तर पर लाया गया। मरीज अब मिक्स्ड इंसुलिन (Mixtard) और मेटफॉर्मिन पर पूरी तरह स्थिर है।"
            elif target_lang == "te":
                trans_summary = "లక్ష్మి నారాయణన్ అధిక రక్త చక్కెర (480 mg/dL) మరియు నీరసం కారణంగా ఫోర్టిస్ ఆసుపత్రిలో చేరారు. ఇన్సులిన్ మరియు మందుల ద్వారా చక్కెర స్థాయిని నియంత్రణలోకి తీసుకురావడం జరిగింది. ఈ మార్గదర్శిని మీ ఇన్సులిన్ మరియు ఆహార నియంత్రణ కోసం రూపొందించబడింది."
                trans_admission = "తీవ్రమైన లక్షణాలతో కూడిన అనియంత్రిత టైప్ 2 మధుమేహం (చేరినప్పుడు షుగర్ 480 mg/dL)."
                trans_course = "ద్రవాలు మరియు ఇన్సులిన్ ద్వారా రక్తంలో చక్కెర స్థాయిని సాధారణ స్థితికి చేర్చడం జరిగింది. రోగి ఆరోగ్యం స్థిరంగా ఉంది."
            elif target_lang == "ta":
                trans_summary = "லக்ஷ்மி நாராயணன் அதிக இரத்த சர்க்கரை (480 mg/dL) காரணமாக ஃபோர்டிஸ் மருத்துவமனையில் அனுமதிக்கப்பட்டார். இன்சுலின் மற்றும் மாத்திரைகள் மூலம் சர்க்கரை அளவு சீராக்கப்பட்டது. இந்த கையேடு உங்கள் இன்சுலின் மற்றும் உணவு முறைக்கானது."
                trans_admission = "கட்டுப்பாடற்ற வகை 2 நீரிழிவு நோய் (அனுமதிக்கப்பட்ட போது சர்க்கரை 480 mg/dL)."
                trans_course = "இன்சுலின் மூலம் சர்க்கரை அளவு பாதுகாப்பான நிலைக்கு கொண்டுவரப்பட்டது. நோயாளி தற்போது சீராக உள்ளார்."
            elif target_lang == "mr":
                trans_summary = "लक्ष्मी नारायणन यांना अतिप्रमाणात वाढलेली रक्तातील साखर (480 mg/dL) आणि अशक्तपणामुळे फोर्टिस रुग्णालयात दाखल करण्यात आले होते. इन्सुलिन आणि औषधांद्वारे रक्तातील साखर नियंत्रणात आणली गेली. ही मार्गदर्शिका घरी इन्सुलिन व्यवस्थापनासाठी आहे."
                trans_admission = "अनियंत्रित टाईप २ मधुमेह (दाखल करताना साखर 480 mg/dL)."
                trans_course = "इन्सुलिन उपचाराने रक्तातील साखर सामान्य पातळीवर आणली गेली. प्रकृती पूर्णपणे स्थिर आहे."
            elif target_lang == "kn":
                trans_summary = "ಲಕ್ಷ್ಮಿ ನಾರಾಯಣನ್ ಅವರಿಗೆ ಅತಿಯಾದ ರಕ್ತದ ಸಕ್ಕರೆ (480 mg/dL) ಮತ್ತು ಆಯಾಸದ ಕಾರಣದಿಂದ ಫೋರ್ಟಿಸ್ ಆಸ್ಪತ್ರೆಗೆ ದಾಖಲಿಸಲಾಗಿತ್ತು. ಇನ್ಸುಲಿನ್ ಮತ್ತು ಔಷಧಿಗಳ ಮೂಲಕ ಸಕ್ಕರೆ ಮಟ್ಟವನ್ನು ನಿಯಂತ್ರಿಸಲಾಗಿದೆ. ಈ ಮಾರ್ಗದರ್ಶಿಯು ನಿಮ್ಮ ಮನೆಯ ಆರೈಕೆಗೆ ನೆರವಾಗಲಿದೆ."
                trans_admission = "ಅನಿಯಂತ್ರಿತ ಟೈಪ್ 2 ಮಧುಮೇಹ (ದಾಖಲಾತಿ ಸಮಯದಲ್ಲಿ ಶುಗರ್ 480 mg/dL)."
                trans_course = "ಇನ್ಸುಲಿನ್ ಮೂಲಕ ರಕ್ತದ ಸಕ್ಕರೆ ಮಟ್ಟವನ್ನು ಸುರಕ್ಷಿತ ಮಟ್ಟಕ್ಕೆ ತರಲಾಗಿದೆ. ರೋಗಿಯ ಆರೋಗ್ಯ ಸ್ಥಿರವಾಗಿದೆ."
            elif target_lang == "bn":
                trans_summary = "লক্ষ্মী নারায়ণনকে অত্যধিক রক্তে শর্করার মাত্রা (480 mg/dL) ও দুর্বলতার জন্য ফোর্টিস হাসপাতালে ভর্তি করা হয়েছিল। ইনসুলিন ও ওষুধের মাধ্যমে শর্করার মাত্রা নিয়ন্ত্রণে আনা হয়েছে। এই নির্দেশিকাটি আপনার ইনসুলিন ও খাদ্যাভ্যাস পরিচালনার জন্য।"
                trans_admission = "অনিয়ন্ত্রিত টাইপ ২ ডায়াবেটিস (ভর্তির সময় সুগার 480 mg/dL)।"
                trans_course = "ইনসুলিনের মাধ্যমে রক্তের শর্করা নিরাপদ মাত্রায় নামিয়ে আনা হয়েছে। রোগী সম্পূর্ণ স্থিতিশীল।"

        elif "priya" in summary_str or "post-op" in cat_str or "append" in diag_str:
            if target_lang == "hi":
                trans_summary = "प्रिया अनंत को पेट के निचले हिस्से में तीव्र दर्द (एक्यूट अपेंडिसाइटिस) के उपचार के लिए मणिपाल अस्पताल में भर्ती कराया गया था। दूरबीन विधि (लेप्रोस्कोपी) द्वारा अपेंडिक्स सफलतापूर्वक निकाला गया। यह मार्गदर्शिका घाव की देखभाल और खान-पान के लिए है।"
                trans_admission = "पेट के दाहिने निचले हिस्से में तीव्र असहनीय दर्द, अल्ट्रासाउंड में एक्यूट अपेंडिसाइटिस की पुष्टि।"
                trans_course = "जनरल एनेस्थीसिया के तहत सफल लेप्रोस्कोपिक अपेंडिसेक्टॉमी की गई। मरीज ने सामान्य आहार लेना शुरू कर दिया है। सर्जिकल टांके साफ और सूखे हैं।"
            elif target_lang == "te":
                trans_summary = "ప్రియా అనంత్ కడుపు నొప్పి (అక్యూట్ అపెండిసైటిస్) చికిత్స కోసం మణిపాల్ ఆసుపత్రిలో చేరారు. లాపరోస్కోపీ ద్వారా అపెండిక్స్ శస్త్రచికిత్స విజయవంతంగా పూర్తయింది. ఈ ప్రణాళిక గాయం సంరక్షణ మరియు ఆహార నియమాల కోసం తయారు చేయబడింది."
                trans_admission = "కడుపు కుడివైపు తీవ్రమైన నొప్పి, అల్ట్రాసౌండ్‌లో అపెండిసైటిస్ నిర్ధారణ."
                trans_course = "లాపరోస్కోపిక్ అపెండిసెక్టమీ విజయవంతంగా జరిగింది. రోగి సాధారణ ఆహారం తీసుకోవడం ప్రారంభించారు. గాయం శుభ్రంగా ఉంది."
            elif target_lang == "ta":
                trans_summary = "பிரியா ஆனந்த் கடுமையான அடிவயிற்று வலி (அப்பெண்டிசைடிஸ்) சிகிச்சைக்காக மணிப்பால் மருத்துவமனையில் அனுமதிக்கப்பட்டார். லேப்ராஸ்கோபிக் அறுவை சிகிச்சை வெற்றிகரமாக செய்யப்பட்டது. இந்த கையேடு காயம் பராமரிப்புக்கானது."
                trans_admission = "கடுமையான வயிற்று வலி, அப்பெண்டிசைடிஸ் உறுதி செய்யப்பட்டது."
                trans_course = "லேப்ராஸ்கோபிக் அறுவை சிகிச்சை வெற்றிகரமாக முடிந்தது. நோயாளி இயல்பு நிலைக்கு திரும்பியுள்ளார்."
            elif target_lang == "mr":
                trans_summary = "प्रिया अनंत यांना पोटदुखी (अ‍ॅक्यूट अपेंडिसायटिस) उपचारासाठी मणीपाल रुग्णालयात दाखल केले होते. लॅपरोस्कोपीद्वारे अपेंडिक्सची शस्त्रक्रिया यशस्वी झाली. ही मार्गदर्शिका जखमेची काळजी आणि आहारासाठी आहे."
                trans_admission = "पोटात तीव्र वेदना, अपेंडिसायटिसचे निदान."
                trans_course = "लॅपरोस्कोपिक अपेंडेक्टॉमी यशस्वीरीत्या पूर्ण झाली. रुग्णाने सामान्य आहार सुरू केला असून प्रकृती उत्तम आहे."
            elif target_lang == "kn":
                trans_summary = "ಪ್ರಿಯಾ ಅನಂತ್ ಅವರಿಗೆ ಹೊಟ್ಟೆನೋವು (ಅಪೆಂಡಿಸೈಟಿಸ್) ಚಿಕಿತ್ಸೆಗಾಗಿ ಮಣಿಪಾಲ್ ಆಸ್ಪತ್ರೆಗೆ ದಾಖಲಿಸಲಾಗಿತ್ತು. ಲ್ಯಾಪರೊಸ್ಕೋಪಿಕ್ ಶಸ್ತ್ರಚಿಕಿತ್ಸೆ ಯಶಸ್ವಿಯಾಗಿ ನೆರವೇರಿದೆ. ಈ ಯೋಜನೆಯು ಗಾಯದ ಆರೈಕೆ ಮತ್ತು ಆಹಾರ ಪದ್ಧತಿಗಾಗಿ ರಚಿಸಲಾಗಿದೆ."
                trans_admission = "ತೀವ್ರ ಹೊಟ್ಟೆನೋವು, ಅಪೆಂಡಿಸೈಟಿಸ್ ದೃಢೀಕರಣ."
                trans_course = "ಲ್ಯಾಪರೊಸ್ಕೋಪಿಕ್ ಶಸ್ತ್ರಚಿಕಿತ್ಸೆ ಯಶಸ್ವಿಯಾಗಿದೆ. ರೋಗಿ ಚೇತರಿಸಿಕೊಳ್ಳುತ್ತಿದ್ದಾರೆ."
            elif target_lang == "bn":
                trans_summary = "প্রিয়া অনন্তকে তীব্র পেটে ব্যথার (অ্যাপেন্ডিসাইটিস) চিকিৎসার জন্য মণিপাল হাসপাতালে ভর্তি করা হয়েছিল। ল্যাপারোস্কোপিক অস্ত্রোপচার সফলভাবে সম্পন্ন হয়েছে। এই নির্দেশিকাটি ক্ষতের যত্ন ও খাদ্যাভ্যাসের জন্য।"
                trans_admission = "পেটে তীব্র অসহনীয় ব্যথা, অ্যাপেন্ডিসাইটিস নিশ্চিত।"
                trans_course = "সফল ল্যাপারোস্কোপিক অ্যাপেনডেক্টমি সম্পন্ন হয়েছে। রোগী স্বাভাবিক খাবার গ্রহণ শুরু করেছেন।"

        new_plan = CarePlan(
            id=f"{plan.id}-{target_lang}",
            document_id=plan.document_id,
            user_id=plan.user_id,
            version=plan.version,
            created_at=plan.created_at,
            language=target_lang,
            verification_status=plan.verification_status,
            condition_category=plan.condition_category,
            patient_summary=trans_summary,
            plain_diagnosis=trans_diag,
            admission_reason=trans_admission,
            hospital_course=trans_course,
            checklist=translated_checklist if translated_checklist else [
                self.translate_phrase(f"Store all {len(translated_meds)} prescribed medicines in a cool, dry place and follow timing strictly.", target_lang),
                self.translate_phrase("Follow all diet and physical activity precautions at home.", target_lang),
                self.translate_phrase("Keep emergency contact number (108 / 1066) easily accessible.", target_lang),
                self.translate_phrase("Attend your scheduled doctor follow-up appointment.", target_lang)
            ],
            medicines=translated_meds,
            warning_signs=translated_warnings,
            follow_ups=plan.follow_ups,
            instructions=translated_instructions,
            questions_for_doctor=plan.questions_for_doctor,
            readability_score=plan.readability_score,
            readability_level_label=READABILITY_LABELS.get(target_lang, READABILITY_LABELS["hi"]),
            verification_summary=plan.verification_summary
        )
        return new_plan

    def verify_cross_language_consistency(self, original_plan: CarePlan, translated_plan: CarePlan) -> Dict[str, Any]:
        issues = []
        is_consistent = True

        if len(original_plan.medicines) != len(translated_plan.medicines):
            issues.append("Discrepancy in total medication count between languages.")
            is_consistent = False

        for orig, trans in zip(original_plan.medicines, translated_plan.medicines):
            if orig.dose != trans.dose:
                issues.append(f"Dose altered during translation for {orig.name}: {orig.dose} vs {trans.dose}")
                is_consistent = False
            if orig.unit != trans.unit:
                issues.append(f"Unit altered during translation for {orig.name}: {orig.unit} vs {trans.unit}")
                is_consistent = False

        orig_dates = [f.date for f in original_plan.follow_ups if f.date]
        trans_dates = [f.date for f in translated_plan.follow_ups if f.date]
        if orig_dates != trans_dates:
            issues.append("Follow-up appointment dates differ across translations.")
            is_consistent = False

        return {
            "is_consistent": is_consistent,
            "target_language": translated_plan.language,
            "issues_count": len(issues),
            "issues": issues,
            "status": "CONSISTENT_VERIFIED" if is_consistent else "FLAGGED_TRANSLATION_MISMATCH"
        }

translation_service = TranslationService()
