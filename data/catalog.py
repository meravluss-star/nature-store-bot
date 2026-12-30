"""The invented catalog of "בריאותי באחריותי". No real products, brands or certificates.

Product row: (name, name_en, type, categories, price, cost, stock, expiry, use, use_en, min_age_months)
Wording is always "supports / meant for", never "cures" (spec.md section 4).
The first four rows are the ones evals/fixtures.json relies on.
"""

CATEGORIES = [
    ("immune", "מערכת החיסון", "Immune system"),
    ("heart", "לב וכלי דם", "Heart and circulation"),
    ("winter", "חורף", "Winter"),
    ("kids", "תינוקות וילדים", "Babies and children"),
    ("urinary", "מערכת השתן", "Urinary system"),
    ("women", "בריאות האישה", "Women's health"),
    ("menopause", "גיל המעבר", "Menopause"),
    ("teens", "נערות", "Teen girls"),
    ("men", "גברים", "Men"),
    ("hygiene", "היגיינה", "Hygiene"),
    ("care", "טיפוח", "Personal care"),
    ("oils", "שמנים ושמנים אתריים", "Oils and essential oils"),
    ("sport", "ספורט", "Sport"),
    ("digestion", "מערכת העיכול", "Digestion"),
    ("sleep", "שינה והרגעה", "Sleep and calm"),
    ("joints", "עצמות ומפרקים", "Bones and joints"),
    ("memory", "זיכרון וריכוז", "Memory and focus"),
    ("energy", "אנרגיה וויטמינים", "Energy and vitamins"),
    ("skin", "עור, שיער וציפורניים", "Skin, hair and nails"),
    ("pregnancy", "הריון והנקה", "Pregnancy and breastfeeding"),
    ("summer", "קיץ והגנה מהשמש", "Summer and sun care"),
    ("senior", "גיל הזהב", "Golden age"),
]

# In these categories the page and the bot add "consult a doctor, pharmacist or practitioner".
CONSULT_CATEGORIES = {"kids", "pregnancy"}

PRODUCTS = [
    ("שמן לבנדר", "Lavender Oil", "oil", ["oils", "sleep"], 40, 18, 12, "2028-05-01", "מיועד לאווירה רגועה לפני השינה, לשימוש חיצוני ובמבער", "Meant for a calm bedtime mood; external use and diffuser", None),
    ("ויטמין C", "Vitamin C", "supplement", ["immune", "winter"], 60, 27, 3, "2027-03-01", "תומך בתפקוד מערכת החיסון", "Supports normal immune function", None),
    ("מגנזיום", "Magnesium", "supplement", ["sleep", "sport"], 55, 24, 0, "2027-09-01", "תומך בתפקוד השרירים ובהרגעה", "Supports muscle function and relaxation", None),
    ("קרם קלנדולה לתינוק", "Baby Calendula Cream", "cosmetic", ["kids", "care"], 48, 20, 8, "2027-06-01", "מיועד לטיפוח עור עדין של תינוקות", "Meant for the care of delicate baby skin", 3),
    ("אכינצאה בטיפות", "Echinacea Drops", "supplement", ["immune", "winter"], 52, 23, 15, "2027-04-01", "תומך במערכת החיסון בעונת החורף", "Supports the immune system in winter", None),
    ("אומגה 3", "Omega 3", "supplement", ["heart", "memory"], 89, 42, 20, "2027-08-01", "תומך בתפקוד הלב והמוח", "Supports heart and brain function", None),
    ("קו-אנזים Q10", "Coenzyme Q10", "supplement", ["heart", "energy"], 96, 45, 9, "2027-11-01", "תומך בייצור אנרגיה בתאים", "Supports energy production in cells", None),
    ("ויטמין D לילדים", "Kids Vitamin D", "supplement", ["kids", "immune"], 45, 19, 18, "2027-07-01", "תומך בעצמות ובמערכת החיסון של ילדים", "Supports children's bones and immunity", 12),
    ("כמוסות חמוציות", "Cranberry Capsules", "supplement", ["urinary", "women"], 68, 31, 11, "2027-05-01", "תומך בתקינות מערכת השתן", "Supports urinary tract health", None),
    ("D-מנוז", "D-Mannose", "supplement", ["urinary"], 74, 34, 6, "2027-10-01", "מיועד לתמיכה במערכת השתן", "Meant to support the urinary system", None),
    ("שמן נר הלילה", "Evening Primrose Oil", "supplement", ["women", "menopause"], 72, 33, 14, "2027-02-01", "תומך באיזון לאורך המחזור החודשי", "Supports balance through the monthly cycle", None),
    ("פורמולת מנופאוזה", "Menopause Blend", "supplement", ["menopause", "women"], 110, 52, 7, "2027-12-01", "מיועד לתמיכה בתקופת גיל המעבר", "Meant to support the menopause years", None),
    ("ברזל עדין", "Gentle Iron", "supplement", ["teens", "energy"], 58, 25, 16, "2027-06-01", "תומך ברמות אנרגיה תקינות", "Supports normal energy levels", None),
    ("ג'ל ניקוי עדין לפנים", "Gentle Face Wash", "cosmetic", ["teens", "care", "hygiene"], 39, 15, 22, "2028-01-01", "מיועד לניקוי יומי של עור צעיר", "Meant for daily cleansing of young skin", None),
    ("אבץ לגבר", "Zinc for Men", "supplement", ["men", "immune"], 49, 21, 13, "2027-09-01", "תומך בחיוניות ובמערכת החיסון", "Supports vitality and immunity", None),
    ("שמן לטיפוח הזקן", "Beard Care Oil", "cosmetic", ["men", "care"], 54, 22, 10, "2028-02-01", "מיועד לריכוך וטיפוח הזקן", "Meant to soften and groom the beard", None),
    ("דאודורנט טבעי", "Natural Deodorant", "cosmetic", ["hygiene", "summer"], 36, 14, 30, "2027-10-01", "מיועד לרעננות יומיומית", "Meant for everyday freshness", None),
    ("סבון שמן זית", "Olive Oil Soap", "cosmetic", ["hygiene", "care"], 22, 8, 40, "2028-06-01", "מיועד לרחצה של גוף וידיים", "Meant for washing hands and body", None),
    ("שמן עץ התה", "Tea Tree Oil", "oil", ["oils", "hygiene", "skin"], 38, 16, 17, "2028-03-01", "מיועד לשימוש חיצוני לניקיון ורעננות", "Meant for external use, for cleanliness and freshness", None),
    ("שמן שקדים", "Almond Oil", "oil", ["oils", "skin", "pregnancy"], 34, 14, 19, "2027-12-01", "מיועד להזנת העור ולעיסוי", "Meant to nourish skin and for massage", None),
    ("אבקת חלבון אפונה", "Pea Protein Powder", "supplement", ["sport", "energy"], 120, 62, 8, "2027-04-01", "תומך בבניית שריר לצד פעילות גופנית", "Supports muscle building alongside exercise", None),
    ("פרוביוטיקה יומית", "Daily Probiotic", "supplement", ["digestion", "immune"], 85, 40, 12, "2027-03-15", "תומך באיזון חיידקי המעי", "Supports a balanced gut flora", None),
    ("אנזימי עיכול", "Digestive Enzymes", "supplement", ["digestion", "senior"], 79, 36, 4, "2027-05-20", "מיועד לתמיכה בעיכול לאחר ארוחה", "Meant to support digestion after meals", None),
    ("ולריאן", "Valerian", "supplement", ["sleep"], 47, 20, 9, "2027-08-01", "תומך בהירגעות לקראת שינה", "Supports winding down before sleep", None),
    ("קולגן לעצמות ומפרקים", "Joint Collagen", "supplement", ["joints", "senior", "sport"], 135, 68, 7, "2027-11-01", "תומך בגמישות המפרקים", "Supports joint flexibility", None),
    ("סידן עם ויטמין D", "Calcium with Vitamin D", "supplement", ["joints", "senior", "menopause"], 63, 28, 21, "2028-01-01", "תומך בשמירה על עצמות", "Supports the maintenance of bones", None),
    ("גינקו בילובה", "Ginkgo Biloba", "supplement", ["memory", "senior"], 66, 29, 10, "2027-07-01", "תומך בריכוז ובזיכרון", "Supports focus and memory", None),
    ("קומפלקס ויטמיני B", "Vitamin B Complex", "supplement", ["energy", "memory", "teens"], 57, 26, 25, "2027-09-15", "תומך בחילוף חומרים ובתפקוד העצבים", "Supports metabolism and nerve function", None),
    ("ביוטין", "Biotin", "supplement", ["skin", "women"], 44, 19, 14, "2027-06-10", "תומך בשיער ובציפורניים", "Supports hair and nails", None),
    ("ולדן להריון", "Prenatal Folate Plus", "supplement", ["pregnancy", "women"], 92, 44, 9, "2027-10-10", "מיועד להשלמה תזונתית בתקופת ההריון", "Meant as a nutritional supplement during pregnancy", None),
    ("משחת פטמות טבעית", "Natural Nipple Balm", "cosmetic", ["pregnancy", "care"], 59, 25, 6, "2027-08-20", "מיועד לטיפוח העור בתקופת ההנקה", "Meant for skin care while breastfeeding", None),
    ("קרם הגנה מינרלי", "Mineral Sunscreen", "cosmetic", ["summer", "skin"], 82, 38, 18, "2027-05-01", "מיועד להגנה על העור מפני השמש", "Meant to protect skin from the sun", None),
    ("ג'ל אלוורה", "Aloe Vera Gel", "cosmetic", ["summer", "care", "skin"], 42, 17, 23, "2027-09-01", "מיועד להרגעת העור אחרי חשיפה לשמש", "Meant to soothe skin after sun exposure", None),
    ("שמן חימום לעיסוי", "Warming Massage Oil", "oil", ["oils", "joints", "winter"], 46, 19, 11, "2028-04-01", "מיועד לעיסוי מרגיע בימים קרים", "Meant for a soothing massage on cold days", None),
]

# (product name or None, category id or None, percent, end date). The highest one wins.
DISCOUNTS = [
    (None, "oils", 15, "2027-12-31"),
    ("ויטמין C", None, 20, "2027-12-31"),
    (None, "immune", 10, "2027-12-31"),
    (None, "summer", 10, "2027-12-31"),
]
