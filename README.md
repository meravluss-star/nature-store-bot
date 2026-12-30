# בריאותי באחריותי

בוט לחנות טבע אינטרנטית עם מוצרים בדויים. פרויקט לימוד.

**מצב:** גרסה ראשונה: צ'אט מוצרים וקטגוריות בדף אינטרנט. נפרסה ל-Railway ב-31.12.2026: https://nature-store-bot-production.up.railway.app (כניסה בשם משתמש וסיסמה). נבדקה בטלפון בכתובת האמיתית. שלבי הפריסה ב-`deploy.md`.

**לוח העבודה:** [GitHub Projects](https://github.com/users/meravluss-star/projects/1)

## מה יש בגרסה הראשונה

- צ'אט על המוצרים, לפי הקטלוג בלבד, בעברית ובאנגלית: התשובה בשפת השאלה בלבד (Claude Haiku 5.5)
- כפתור "קטגוריות" שנפתח לרשימה של 22 קטגוריות; בחירה מציגה את המוצרים הבדויים, עם תמונת אריזה (שנוצרה בכלי תמונות, או ציור), מחיר, הנחה (הגבוהה קובעת) וכשרות
- כניסה בשם משתמש וסיסמת לקוחות, ושיחה נפרדת לכל דפדפן
- אבטחה: קישורים מוסרים ולא נפתחים, קבצים נדחים, חסימה אחרי 5 ניסיונות כניסה כושלים
- מגבלות: 500 תווים, 30 הודעות בשעה, 1$ ביום על Claude
- עיצוב "אזמרגד ומנטה" למחשב, לטאבלט ולטלפון

## מתוכנן להמשך

טלגרם, בקשת מוצר שאין בחנות, מועדון לקוחות, ולבעלת החנות: חשבוניות, דוח בוקר, מלאי, הנחות, מכירות ורווח והפסד. ראו `spec.md` 10.1.

## הרצה במחשב

צריך Python 3.12. מעתיקים את `.env.example` ל-`.env`, וממלאים `ANTHROPIC_API_KEY`, `CUSTOMER_USERNAME`, `CUSTOMER_PASSWORD` ו-`SESSION_SECRET`.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app
```

פותחים את http://localhost:8000

## בדיקות

- `tests/test_app.py` (pytest): כניסה, מגבלות, הנחות, אבטחה וקטלוג, עם מודל מדומה
- `tests/*.test.js`: ה-grader, הגדרות הריפו, ובדיקות קבלה שממתינות
- `evals/`: 30 מקרי בדיקה ו-grader. עדיין אין ציון
- `.github/workflows/ci.yml`: מריץ את הבדיקות בכל Pull Request

```powershell
.venv\Scripts\python -m pytest -q
npm test
```

## מסמכים

| קובץ | מה יש בו |
|---|---|
| [spec.md](spec.md) | מה בונים, ומתי זה "גמור" |
| [architecture.md](architecture.md) | רכיבים, נתונים, מודלים והחלטות |
| [practice.md](practice.md) | איך עובדים על כל כרטיס |
