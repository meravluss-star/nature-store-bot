# פריסה ל-Railway (כרטיס 24)

אושר ב-31.12.2026. ערכים של מפתחות וסיסמאות לא נכתבים כאן, רק שמות.

## שלב 1: הקוד מוכן (בוצע 31.12.2026)
- do: לוודא ש-`main` ירוק ושאין מפתח בקוד
- done when: בדיקת CI עברה, `git grep sk-ant-` לא מוצא מפתח
- rollback: אין מה לבטל

## שלב 2: פרויקט
- do: New Project → Deploy from GitHub repo → nature-store-bot, אזור EU West, Generate Domain
- done when: הבנייה הצליחה ויש כתובת (כישלון ב-`/health` צפוי לפני שלב 4)
- תוצאה (31.12.2026): הפרויקט `secure-wholeness`, EU West, https://nature-store-bot-production.up.railway.app (פורט 8080). `/health` מחזיר 503 עד שלב 4.
- rollback: מחיקת הפרויקט

## שלב 3: מסד נתונים
- do: להוסיף PostgreSQL, ובשירות האתר `DATABASE_URL=${{Postgres.DATABASE_URL}}`
- done when: המשתנה מוגדר
- תוצאה (31.12.2026): PostgreSQL ב-EU West, 8 טבלאות נוצרו. אין גיבויים בחשבון Trial (דורש Pro). `/health` מדווח רק על מפתח חסר.
- rollback: להסיר את המשתנה

## שלב 4: הגדרות
- do: `APP_ENV=production`, `CUSTOMER_PASSWORD`, `SESSION_SECRET`, `ANTHROPIC_API_KEY`
- done when: `GET /health` מחזיר ok
- תוצאה (31.12.2026): הוגדרו ארבעת המשתנים, `/health` מחזיר ok, HSTS פעיל. שמות המשתנים רגישים לאותיות גדולות. השלב הבא: 5.
- rollback: לתקן את השם שהשגיאה מציינת

## שלב 5: בדיקה בכתובת האמיתית
- do: כניסה מהטלפון, שאלה בעברית ובאנגלית, קטגוריות
- done when: הכל עובד ב-https
- תוצאה (31.12.2026): המשתמש/ת בדק/ה בטלפון ודיווח/ה שהכול עבד.
- rollback: Redeploy לגרסה הקודמת

## שלב 6: תיעוד
- do: כתובת ותאריך כאן, ב-README וב-architecture.md, דרך PR
- done when: ה-PR מוזג

## שלב 7: הגשה
- do: כתובת וסיסמה למרצה
- done when: נשלח

## שינוי: שם משתמש בכניסה
- do: להוסיף ב-Railway את `CUSTOMER_USERNAME` **לפני** מיזוג ה-PR, ולמזג
- done when: `/health` מחזיר ok, וכניסה עם שם משתמש וסיסמה עובדת
- rollback: Redeploy לגרסה הקודמת

## לא בגרסה הזו
אין דוח בוקר (cron), אין סביבת staging, אין Dockerfile.
