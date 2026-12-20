"""Hand-written gold set for casual-Roman suggestions.

CAUTION: written by me (an AI), not by native Sharada/Kashmiri writers. It is a
regression benchmark, not proof of correctness. Entries list the casual
spellings people type and every Devanagari spelling accepted as right
(anusvara vs nasal conjunct variants are both accepted).

DEV entries were used while tuning the priors. TEST entries were never looked
at during tuning; report accuracy on TEST only.
"""
DEV = [
    (["vinayak"], {"विनायक"}), (["ganesh"], {"गणेश"}), (["krishna", "krishn"], {"कृष्ण"}),
    (["ram"], {"राम"}), (["shiv", "shiva"], {"शिव"}), (["sita"], {"सीता"}),
    (["lakshmi"], {"लक्ष्मी"}), (["saraswati"], {"सरस्वती"}), (["hanuman"], {"हनुमान"}),
    (["arjun"], {"अर्जुन"}), (["ashok"], {"अशोक"}), (["anil"], {"अनिल"}),
    (["sunil"], {"सुनील"}), (["vijay"], {"विजय"}), (["sanjay"], {"संजय", "सञ्जय"}),
    (["rajesh"], {"राजेश"}), (["suresh"], {"सुरेश"}), (["ramesh"], {"रमेश"}),
    (["mahesh"], {"महेश"}), (["dinesh"], {"दिनेश"}), (["rakesh"], {"राकेश"}),
    (["amit"], {"अमित"}), (["rohit"], {"रोहित"}), (["rahul"], {"राहुल"}),
    (["priya"], {"प्रिया"}), (["anita"], {"अनीता"}), (["kavita"], {"कविता"}),
    (["pooja", "puja"], {"पूजा"}), (["radha"], {"राधा"}), (["meera", "mira"], {"मीरा"}),
    (["geeta", "gita"], {"गीता"}), (["deepak", "dipak"], {"दीपक"}), (["manoj"], {"मनोज"}),
    (["vikram"], {"विक्रम"}), (["vivek"], {"विवेक"}), (["arun"], {"अरुण"}),
    (["kiran"], {"किरण"}), (["mohan"], {"मोहन"}), (["gopal"], {"गोपाल"}),
    (["narayan"], {"नारायण"}), (["sanskrit"], {"संस्कृत", "सन्स्कृत"}),
    (["bharat"], {"भारत"}), (["hindi"], {"हिंदी", "हिन्दी"}), (["kashmir"], {"कश्मीर"}),
    (["delhi"], {"दिल्ली"}), (["namaste"], {"नमस्ते"}), (["dhanyavad"], {"धन्यवाद"}),
    (["shanti"], {"शांति", "शान्ति"}), (["prem"], {"प्रेम"}), (["guru"], {"गुरु"}),
    (["dharma"], {"धर्म"}), (["karma"], {"कर्म"}), (["yoga"], {"योग"}),
    (["mantra"], {"मंत्र", "मन्त्र"}), (["gyan"], {"ज्ञान"}), (["vidya"], {"विद्या"}),
    (["pustak"], {"पुस्तक"}), (["swagat"], {"स्वागत"}), (["sharada"], {"शारदा"}),
    (["srinagar"], {"श्रीनगर"}), (["amarnath"], {"अमरनाथ"}),
]
TEST = [
    (["ajay"], {"अजय"}), (["naresh"], {"नरेश"}), (["mukesh"], {"मुकेश"}),
    (["neha"], {"नेहा"}), (["sneha"], {"स्नेहा"}), (["pradeep"], {"प्रदीप"}),
    (["pramod"], {"प्रमोद"}), (["vinod"], {"विनोद"}), (["varun"], {"वरुण"}),
    (["tarun"], {"तरुण"}), (["sohan"], {"सोहन"}), (["vishnu"], {"विष्णु"}),
    (["indra"], {"इंद्र", "इन्द्र"}), (["surya"], {"सूर्य"}), (["chandra"], {"चंद्र", "चन्द्र"}),
    (["brahma"], {"ब्रह्मा"}), (["parvati"], {"पार्वती"}), (["durga"], {"दुर्गा"}),
    (["mumbai"], {"मुंबई", "मुम्बई"}), (["veda"], {"वेद"}), (["mitra"], {"मित्र"}),
    (["kaul"], {"कौल"}), (["raina"], {"रैना"}), (["dhar"], {"धर"}),
    (["pandit"], {"पंडित", "पण्डित"}), (["gulmarg"], {"गुलमर्ग"}),
    (["anantnag"], {"अनंतनाग", "अनन्तनाग"}), (["vitasta"], {"वितस्ता"}),
    (["jhelum"], {"झेलम"}), (["shankar"], {"शंकर", "शङ्कर"}), (["ganga"], {"गंगा", "गङ्गा"}),
    (["yamuna"], {"यमुना"}), (["himalaya"], {"हिमालय"}), (["ayodhya"], {"अयोध्या"}),
    (["mathura"], {"मथुरा"}), (["kailash"], {"कैलाश"}), (["sundar"], {"सुंदर", "सुन्दर"}),
    (["ashish"], {"आशीष"}), (["harish"], {"हरीश"}), (["satish"], {"सतीश"}),
    (["girish"], {"गिरीश"}), (["mahendra"], {"महेंद्र", "महेन्द्र"}),
    (["rajendra"], {"राजेंद्र", "राजेन्द्र"}), (["ravi"], {"रवि"}), (["kamal"], {"कमल"}),
    (["sandeep"], {"संदीप", "सन्दीप"}), (["prakash"], {"प्रकाश"}), (["subhash"], {"सुभाष"}),
    (["umesh"], {"उमेश"}), (["lalit"], {"ललित"}), (["nitin"], {"नितिन"}),
    (["rekha"], {"रेखा"}), (["usha"], {"उषा"}), (["asha"], {"आशा"}),
    (["sapna"], {"सपना"}), (["jyoti"], {"ज्योति"}), (["bhakti"], {"भक्ति"}),
    (["gyaan"], {"ज्ञान"}), (["saraswat"], {"सारस्वत"}),
]
