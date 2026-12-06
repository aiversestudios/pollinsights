"""Hand-written Telugu / Hindi labels for the talking-points engine (pipeline/build_talking_points.py).

These are translations of labels that already exist in promises.json / ventures.json / issues data.
Every number inside a translation must also appear in the English source text; build_talking_points.py
checks this and falls back to English if a label no longer matches its source.
"""

SEAT = {  # ac_no: (te, hi)
    2: ("చెన్నూర్", "चेन्नूर"), 3: ("బెల్లంపల్లి", "बेल्लमपल्ली"), 4: ("మంచిర్యాల", "मंचेरियाल"),
    43: ("మేడ్చల్", "मेड़चल"), 44: ("మల్కాజ్‌గిరి", "मल्काजगिरी"), 45: ("కుత్బుల్లాపూర్", "क़ुतुबुल्लापुर"),
    46: ("కూకట్‌పల్లి", "कूकटपल्ली"), 47: ("ఉప్పల్", "उप्पल"), 57: ("ముషీరాబాద్", "मुशीराबाद"),
    58: ("మలక్‌పేట్", "मलकपेट"), 59: ("అంబర్‌పేట్", "अंबरपेट"), 60: ("ఖైరతాబాద్", "ख़ैरताबाद"),
    61: ("జూబ్లీహిల్స్", "जुबली हिल्स"), 62: ("సనత్‌నగర్", "सनतनगर"), 63: ("నాంపల్లి", "नामपल्ली"),
    64: ("కార్వాన్", "कारवान"), 65: ("గోషామహల్", "गोशामहल"), 66: ("చార్మినార్", "चारमीनार"),
    67: ("చాంద్రాయణగుట్ట", "चंद्रायनगुट्टा"), 68: ("యాకుత్‌పురా", "याकूतपुरा"), 69: ("బహదూర్‌పురా", "बहादुरपुरा"),
    70: ("సికింద్రాబాద్", "सिकंदराबाद"), 71: ("సికింద్రాబాద్ కంటోన్మెంట్", "सिकंदराबाद कैंटोनमेंट"),
}

CAT = {  # issue category id: (en, te, hi)
    "water": ("water supply", "నీటి సరఫరా", "पानी की सप्लाई"),
    "roads": ("roads and traffic", "రోడ్లు, ట్రాఫిక్", "सड़कें और ट्रैफ़िक"),
    "housing": ("housing", "ఇళ్ల సమస్య", "मकान"),
    "jobs": ("jobs", "ఉద్యోగాలు", "रोज़गार"),
    "health": ("health care", "ఆరోగ్యం, వైద్యం", "सेहत और इलाज"),
    "education": ("education", "చదువు", "पढ़ाई"),
    "power": ("electricity", "కరెంటు", "बिजली"),
    "drainage": ("drainage and floods", "డ్రైనేజీ, వరదలు", "नाले और बाढ़"),
    "garbage": ("garbage and sanitation", "చెత్త, పారిశుధ్యం", "कचरा और सफ़ाई"),
    "law_order": ("law and order", "శాంతిభద్రతలు", "क़ानून-व्यवस्था"),
    "farmers": ("farmers' issues", "రైతుల సమస్యలు", "किसानों के मसले"),
    "welfare": ("welfare schemes", "సంక్షేమ పథకాలు", "कल्याण योजनाएँ"),
    "musi": ("the Musi river", "మూసీ నది", "मूसी नदी"),
    "other": ("other issues", "ఇతర అంశాలు", "दूसरे मसले"),
}

STATUS = {  # (en, te, hi)
    "delivered": ("delivered", "అమలైంది", "लागू हो चुका है"),
    "partial": ("partly delivered", "పాక్షికంగానే అమలైంది", "आधा-अधूरा लागू हुआ है"),
    "in_progress": ("in progress", "పనులు జరుగుతున్నాయి", "काम चल रहा है"),
    "stalled": ("stalled", "ఆగిపోయింది", "रुका हुआ है"),
    "not_started": ("not started", "ఇంకా మొదలుకాలేదు", "अभी शुरू नहीं हुआ"),
    "unverified": ("unverified", "ధృవీకరణ కాలేదు", "पुष्टि नहीं हुई"),
}

MONTH = {
    "te": ["జనవరి", "ఫిబ్రవరి", "మార్చి", "ఏప్రిల్", "మే", "జూన్", "జులై", "ఆగస్టు", "సెప్టెంబర్", "అక్టోబర్", "నవంబర్", "డిసెంబర్"],
    "hi": ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"],
    "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
}

# id: (en short label, te, hi)
ITEM = {
    "inc-mahalakshmi-2500": ("₹2,500 a month for women (Mahalakshmi)", "మహాలక్ష్మి – మహిళలకు నెలకు ₹2,500", "महालक्ष्मी – महिलाओं को हर महीने ₹2,500"),
    "inc-mahalakshmi-lpg500": ("LPG cylinder at ₹500", "₹500కే గ్యాస్ సిలిండర్", "₹500 में गैस सिलेंडर"),
    "inc-mahalakshmi-bus": ("free bus travel for women", "మహిళలకు ఉచిత బస్సు ప్రయాణం", "महिलाओं के लिए मुफ़्त बस सफ़र"),
    "inc-rythu-bharosa-15000": ("Rythu Bharosa ₹15,000 per acre a year", "రైతు భరోసా – ఎకరానికి ఏటా ₹15,000", "रैतु भरोसा – हर एकड़ पर सालाना ₹15,000"),
    "inc-rythu-bharosa-labour": ("₹12,000 a year for agricultural labourers", "వ్యవసాయ కూలీలకు ఏటా ₹12,000", "खेत मज़दूरों को सालाना ₹12,000"),
    "inc-paddy-bonus-500": ("₹500 per quintal bonus on paddy", "వడ్లకు క్వింటాలుకు ₹500 బోనస్", "धान पर हर क्विंटल ₹500 बोनस"),
    "inc-gruha-jyothi": ("200 units of free electricity (Gruha Jyothi)", "గృహజ్యోతి – 200 యూనిట్ల ఉచిత కరెంటు", "गृह ज्योति – 200 यूनिट मुफ़्त बिजली"),
    "inc-indiramma-indlu": ("Indiramma houses: a house site and ₹5 lakh", "ఇందిరమ్మ ఇళ్లు – ఇంటి స్థలం, ₹5 లక్షలు", "इंदिरम्मा घर – प्लॉट और ₹5 लाख"),
    "inc-indiramma-activists-plot": ("250 sq. yd house sites for Telangana movement activists", "తెలంగాణ ఉద్యమకారులకు 250 గజాల ఇంటి స్థలం", "तेलंगाना आंदोलनकारियों को 250 गज़ का प्लॉट"),
    "inc-vidya-bharosa": ("Vidya Bharosa ₹5 lakh card for students", "విద్యార్థులకు ₹5 లక్షల విద్యా భరోసా కార్డు", "छात्रों के लिए ₹5 लाख का विद्या भरोसा कार्ड"),
    "inc-intl-schools": ("a Telangana International School in every mandal", "ప్రతి మండలంలో తెలంగాణ ఇంటర్నేషనల్ స్కూల్", "हर मंडल में तेलंगाना इंटरनेशनल स्कूल"),
    "inc-cheyutha-4000": ("₹4,000 monthly pension (Cheyutha)", "చేయూత – నెలకు ₹4,000 పింఛను", "चेयूता – हर महीने ₹4,000 पेंशन"),
    "inc-aarogyasri-10l": ("Aarogyasri health cover up to ₹10 lakh", "ఆరోగ్యశ్రీ – ₹10 లక్షల వరకు ఉచిత వైద్యం", "आरोग्यश्री – ₹10 लाख तक इलाज"),
    "inc-crop-loan-waiver": ("crop loan waiver up to ₹2 lakh", "₹2 లక్షల వరకు పంట రుణమాఫీ", "₹2 लाख तक फ़सल क़र्ज़ माफ़ी"),
    "inc-2-lakh-jobs": ("2 lakh government jobs in the first year, with a job calendar", "మొదటి ఏడాదిలోనే 2 లక్షల ప్రభుత్వ ఉద్యోగాలు, జాబ్ క్యాలెండర్", "पहले साल में 2 लाख सरकारी नौकरियाँ और जॉब कैलेंडर"),
    "inc-unemployment-allowance": ("₹4,000 monthly unemployment allowance for youth", "నిరుద్యోగ యువతకు నెలకు ₹4,000 భృతి", "बेरोज़गार नौजवानों को हर महीने ₹4,000 भत्ता"),
    "inc-crop-insurance": ("insurance for major crops", "ప్రధాన పంటలకు బీమా", "मुख्य फ़सलों का बीमा"),
    "inc-ops": ("restoring the Old Pension Scheme", "పాత పింఛను విధానం (OPS) పునరుద్ధరణ", "पुरानी पेंशन योजना (OPS) की बहाली"),
    "inc-singareni-workers": ("Singareni workers: compassionate appointments, safety and schools", "సింగరేణి కార్మికులు – కారుణ్య నియామకాలు, భద్రత, విద్యాసంస్థలు", "सिंगरेणी मज़दूर – अनुकंपा नियुक्ति, सुरक्षा और स्कूल"),
    "loc-oldcity-metro": ("the Old City Metro (MGBS–Chandrayangutta, 7.5 km)", "ఓల్డ్ సిటీ మెట్రో (ఎంజీబీఎస్–చాంద్రాయణగుట్ట, 7.5 కి.మీ.)", "ओल्ड सिटी मेट्रो (MGBS–चंद्रायनगुट्टा, 7.5 किमी)"),
    "loc-metro-2b-medchal": ("Metro Phase II-B (JBS–Medchal and JBS–Shamirpet)", "మెట్రో ఫేజ్ II-B (జేబీఎస్–మేడ్చల్, జేబీఎస్–శామీర్‌పేట్)", "मेट्रो फ़ेज़ II-B (JBS–मेड़चल और JBS–शामीरपेट)"),
    "loc-uppal-elevated": ("the Uppal–Narapally elevated corridor (6.2 km)", "ఉప్పల్–నారపల్లి ఎలివేటెడ్ కారిడార్ (6.2 కి.మీ.)", "उप्पल–नारापल्ली एलिवेटेड कॉरिडोर (6.2 किमी)"),
    "loc-paradise-corridors": ("the Paradise–Shamirpet and Paradise–Dairy Farm elevated corridors", "ప్యారడైజ్–శామీర్‌పేట్, ప్యారడైజ్–డెయిరీ ఫామ్ ఎలివేటెడ్ కారిడార్లు", "पैराडाइज़–शामीरपेट और पैराडाइज़–डेयरी फ़ार्म एलिवेटेड कॉरिडोर"),
    "loc-kukatpally-flyovers": ("the twin flyovers at Kukatpally 'Y' junction and IDL Lake junction", "కూకట్‌పల్లి 'వై' జంక్షన్, ఐడీఎల్ లేక్ జంక్షన్ జంట ఫ్లైఓవర్లు", "कूकटपल्ली 'Y' जंक्शन और IDL लेक जंक्शन के जुड़वाँ फ़्लाईओवर"),
    "loc-ogh-goshamahal": ("the new Osmania General Hospital at Goshamahal (2,000 beds)", "గోషామహల్‌లో కొత్త ఉస్మానియా జనరల్ హాస్పిటల్ (2,000 పడకలు)", "गोशामहल में नया उस्मानिया जनरल अस्पताल (2,000 बेड)"),
    "loc-amberpet-flyover": ("the Amberpet–Golnaka flyover", "అంబర్‌పేట్–గోల్నాక ఫ్లైఓవర్", "अंबरपेट–गोलनाका फ़्लाईओवर"),
    "loc-godavari-water": ("the Godavari drinking-water scheme Phase II & III (20 TMC)", "గోదావరి తాగునీటి పథకం ఫేజ్ II & III (20 టీఎంసీలు)", "गोदावरी पीने के पानी की योजना फ़ेज़ II और III (20 TMC)"),
    "loc-musi-phase1": ("Musi Riverfront Phase-1 (21 km)", "మూసీ రివర్‌ఫ్రంట్ ఫేజ్-1 (21 కి.మీ.)", "मूसी रिवरफ़्रंट फ़ेज़-1 (21 किमी)"),
    "loc-cantonment-merger": ("merging the Cantonment's civil areas with GHMC", "కంటోన్మెంట్ పౌర ప్రాంతాలను జీహెచ్‌ఎంసీలో విలీనం", "कैंटोनमेंट के सिविल इलाक़ों का GHMC में विलय"),
    "loc-malkajgiri-rub": ("the Vajpayee Nagar RUB and Safilguda subway", "వాజ్‌పేయి నగర్ ఆర్‌యూబీ, సఫిల్‌గూడ సబ్‌వే", "वाजपेयी नगर RUB और सफ़िलगुड़ा सबवे"),
    "loc-jubilee-hills-assurances": ("the Jubilee Hills by-election assurances: drinking water, internal roads, a government junior and degree college", "జూబ్లీహిల్స్ ఉపఎన్నిక హామీలు – తాగునీరు, అంతర్గత రోడ్లు, ప్రభుత్వ జూనియర్, డిగ్రీ కాలేజీ", "जुबली हिल्स उपचुनाव के वादे – पीने का पानी, अंदरूनी सड़कें, सरकारी जूनियर और डिग्री कॉलेज"),
    "loc-mancherial-rallavagu": ("the Rallavagu flood-protection wall in Mancherial town (6.7 km)", "మంచిర్యాల పట్టణంలో రాళ్లవాగు కరకట్ట (6.7 కి.మీ.)", "मंचेरियाल शहर में रल्लावागु बाढ़-सुरक्षा दीवार (6.7 किमी)"),
    "loc-chennur-lift": ("the Chennur lift irrigation scheme (about 1 lakh acres)", "చెన్నూర్ ఎత్తిపోతల పథకం (సుమారు 1 లక్ష ఎకరాలు)", "चेन्नूर लिफ़्ट सिंचाई योजना (लगभग 1 लाख एकड़)"),
    "loc-bellampalli-package": ("a special development package for Bellampalli", "బెల్లంపల్లికి ప్రత్యేక అభివృద్ధి ప్యాకేజీ", "बेल्लमपल्ली के लिए विशेष विकास पैकेज"),
    "loc-singareni-new-mines": ("Singareni's 9 new mine projects", "సింగరేణి 9 కొత్త గనుల ప్రాజెక్టులు", "सिंगरेणी की 9 नई खदान परियोजनाएँ"),
}

# Musi proposed solutions, matched by the first words of the English text in ventures.json
MUSI_SOL = [
    ("Sewage first", "ముందు మురుగు ఆపాలి: మూసీలో కలిసే ప్రతి నాలాను అడ్డుకుని, 729 MLD శుద్ధి లోటును రివర్‌ఫ్రంట్ నిర్మాణాలకంటే ముందే పూడ్చాలి. ప్రతి STP నుంచి వదిలే నీటి నాణ్యతను ప్రతి నెలా ప్రజల ముందు పెట్టాలి.",
     "पहले गंदा पानी रोकें: मूसी में गिरने वाले हर नाले को रोकें और 729 MLD ट्रीटमेंट की कमी रिवरफ़्रंट के निर्माण से पहले पूरी करें। हर STP से छोड़े जाने वाले पानी की क्वालिटी हर महीने सार्वजनिक करें।"),
    ("Clean the river without demolition", "ఇళ్లు కూల్చకుండానే నది శుభ్రం: పూడిక తీత, చెత్త–శిథిలాల తొలగింపు, ఉన్న నదీ ప్రవాహ పరిధిలోనే అంచుల్లో చిత్తడి నేలల పునరుద్ధరణ.",
     "घर गिराए बिना नदी की सफ़ाई: गाद निकालना, कचरा और मलबा हटाना, और मौजूदा धारा के अंदर ही किनारों की वेटलैंड को बहाल करना।"),
    ("Rehabilitate people where they live", "ఉన్నచోటే పునరావాసం: నది గర్భంలోని కుటుంబాలకు అక్కడే పునర్నిర్మాణం లేదా 2–3 కి.మీ. లోపే స్థలాలు, RFCTLARR చట్టం 2013 ప్రకారం. ప్రత్యామ్నాయ ఇల్లు సిద్ధమై, ప్రజలు అంగీకరించే వరకు ఒక్క ఇల్లూ కూల్చకూడదు.",
     "जहाँ रहते हैं वहीं पुनर्वास: नदी तल के परिवारों के लिए वहीं नया निर्माण या 2–3 किमी के अंदर प्लॉट, RFCTLARR क़ानून 2013 के मुताबिक़। जब तक दूसरा घर तैयार न हो और लोग राज़ी न हों, कोई घर नहीं गिराया जाएगा।"),
    ("Make flood safety evidence-based", "వరద భద్రత ఆధారాలతోనే: ఏ ఇంటికి గుర్తు వేయకముందే సర్వే చేసిన FTL, బఫర్ హద్దులు, వరద నమూనాను ప్రజల ముందు పెట్టాలి; నివాసులు అభ్యంతరం చెబుతున్న 'RB-X' గుర్తులపై స్వతంత్ర సమీక్ష జరగాలి.",
     "बाढ़ से सुरक्षा सबूतों के आधार पर: कोई निशान लगाने से पहले सर्वे की गई FTL, बफ़र सीमा और बाढ़ मॉडल सार्वजनिक करें; जिन 'RB-X' निशानों पर लोगों को एतराज़ है, उनकी स्वतंत्र जाँच हो।"),
    ("Heritage and tourism", "వారసత్వం, పర్యాటకం: పురానాపూల్ సహా పాతబస్తీ వంతెనలు, నది ఒడ్డు వారసత్వ కట్టడాలను పునరుద్ధరించి చార్మినార్‌కు అనుసంధానమైన నడక మార్గంగా తీర్చిదిద్దాలి – ఆధునిక బంగారు తెలంగాణకు నమూనాగా.",
     "विरासत और पर्यटन: पुराना पुल समेत पुराने शहर के पुलों और नदी किनारे की विरासत को बहाल करके चारमीनार से जुड़ा पैदल सर्किट बनाएँ – आधुनिक सुनहरे तेलंगाना की मिसाल।"),
    ("Restore flow with Godavari water", "గోదావరి నీటితో ప్రవాహం: జంట జలాశయాల ద్వారా 2.5 టీఎంసీల గోదావరి నీటితో మూసీలో మురుగు కాదు, శుభ్రమైన నీరు పారాలి.",
     "गोदावरी के पानी से बहाव: जुड़वाँ जलाशयों के ज़रिए 2.5 TMC गोदावरी पानी, ताकि मूसी में गंदा पानी नहीं, साफ़ पानी बहे।"),
]
MUSI_POSITION = ("Renovation does not need destruction",
                 "పునరుద్ధరణకు విధ్వంసం అవసరం లేదు – నదిని శుభ్రం చేద్దాం, ఉన్నచోటే పునరావాసం కల్పిద్దాం, పర్యాటకాన్ని పెంచుదాం – ఇదే ఆధునిక బంగారు తెలంగాణ.",
                 "सुधार के लिए तोड़-फोड़ ज़रूरी नहीं – नदी साफ़ करें, लोगों को वहीं बसाएँ, पर्यटन बढ़ाएँ – यही आधुनिक सुनहरा तेलंगाना है।")

SECTOR = {  # ventures sector id: (te, hi)
    "water": ("నీరు", "पानी"), "connectivity": ("రవాణా అనుసంధానం", "कनेक्टिविटी"), "insurance": ("బీమా", "बीमा"),
    "farmers": ("రైతులు", "किसान"), "electricity": ("విద్యుత్", "बिजली"), "coal": ("బొగ్గు", "कोयला"),
    "education": ("విద్య", "शिक्षा"), "health": ("ఆరోగ్యం", "सेहत"), "housing": ("గృహనిర్మాణం", "आवास"),
    "urban": ("పట్టణ మౌలిక వసతులు", "शहरी ढाँचा"), "others": ("ఇతరాలు", "अन्य"),
}
