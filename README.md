# CSS/PMS Daily Brief Bot: WhatsApp approval, then Instagram post

**How it works every day**
1. At 7:00 am, a free cron service calls your app.
2. Claude reads today's Dawn and The Nation and writes the brief, and the app draws 5 to 9 carousel slides.
3. The slides and caption arrive on **your WhatsApp**.
4. You reply:
   - `OK`: the app posts the carousel to Instagram and sends you the link
   - `EDIT: make slide 3 simpler`: Claude revises it and you get a new preview
   - `SKIP`: nothing is posted today
   - `PREVIEW`: the app sends the preview again
   - `RUN`: the app makes a fresh brief now

Only your own WhatsApp number can control the bot. Messages from any other number are ignored.

---

## Step 1: Instagram (5 minutes)
1. Instagram app → Settings → **Account type and tools** → **Switch to Professional account** (Creator or Business).
2. Create a **Facebook Page** for your brand, if you don't have one already.
3. Instagram → Settings → **Linked accounts / Accounts Center**: link the Instagram account to that Facebook Page.

## Step 2: Meta developer app (20 minutes)
1. Go to <https://developers.facebook.com> → **My Apps** → **Create App** → choose **Business** type.
2. In the app, add the product **WhatsApp**. Meta gives you a free **test phone number**.
   - In WhatsApp → **API Setup**: add **your own number** as a recipient and verify it with the code Meta sends.
   - Copy the **Phone number ID** and save it as `WA_PHONE_NUMBER_ID`.
3. Add the product **Instagram** (choose *Instagram API with Facebook Login*).
4. **Permanent token:** go to business.facebook.com → Settings → Users → **System users** → Add (Admin) → **Add assets** (your app, your Page and your Instagram account) → **Generate token** with these permissions:
   `whatsapp_business_messaging, whatsapp_business_management, instagram_basic, instagram_content_publish, pages_show_list, pages_read_engagement, business_management`
   Save the token as both `WA_TOKEN` and `IG_TOKEN`.
5. **Instagram user ID:** open Graph API Explorer and run
   `me/accounts?fields=name,instagram_business_account`. Each `instagram_business_account.id` goes into `IG_ACCOUNTS` (already filled in: @cssvission auto-posts, @irizmemon posts only after your OK).
6. **WhatsApp template.** WhatsApp blocks a business from messaging you first unless you've chatted in the last 24 hours, so the bot falls back to a template when needed. Go to WhatsApp Manager → **Message templates** → Create:
   - Name: `daily_brief_ready`, Category: **Utility**, Language: English
   - Body: `Your daily CSS/PMS brief is ready. Reply anything to see the preview.`
   - Approval usually takes from a few minutes to a day. If you reply `OK` every morning, the chat window stays open and the template is rarely needed.

## Step 3: Anthropic API key (3 minutes)
Go to <https://console.anthropic.com> → API Keys → Create, then add a little credit. Save the key as `ANTHROPIC_API_KEY`.
Expect very roughly $0.10–0.40 per daily brief, depending on how much it searches.

## Step 4: Host the app on Render (10 minutes)
1. Put this folder in a **private** GitHub repository.
2. Go to <https://render.com> → New → **Web Service** → pick the repository.
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn app:app --host 0.0.0.0 --port $PORT`
   - The free plan works but sleeps when idle, so the first reply can take about a minute to wake it. The Starter plan (about $7/month) is always on.
3. Add these **Environment Variables**:

| Name | Value |
|---|---|
| `ANTHROPIC_API_KEY` | from Step 3 |
| `WA_TOKEN` | the permanent WhatsApp token (saved in your Notes) |
| `IG_USER_TOKEN` | your long-lived token from the Access Token Debugger (valid until 8 Feb 2027; the bot uses it to get a never-expiring Page token) |
| `WA_PHONE_NUMBER_ID` | from Step 2 |
| `OWNER_WHATSAPP` | your number with country code and no +, e.g. `923001234567` (required) |
| `WA_VERIFY_TOKEN` | any secret word, e.g. `khairpur-brief-77` |
| `IG_ACCOUNTS` (optional) | already set in config.py; override only to change accounts |
| `PUBLIC_BASE_URL` | your Render URL, e.g. `https://css-brief.onrender.com` |
| `RUN_SECRET` | another secret word |
| `BRAND_HANDLE` | e.g. `@css_daily_brief` |
| `BRAND_NAME` | e.g. `Daily Editorial Brief` |
| `PAPERS` (optional) | default `Dawn, The Nation`; can add `The Express Tribune, Business Recorder` |

4. **Connect the WhatsApp webhook:** in the Meta app go to WhatsApp → **Configuration** → Webhook:
   - Callback URL: `https://YOUR-APP.onrender.com/webhook`
   - Verify token: the same value as `WA_VERIFY_TOKEN`
   - Click **Verify and save**, then **subscribe to `messages`**.

## Step 5: Schedule it for 7:00 am (3 minutes)

**Keep-awake (needed on Render's free plan):** add a cronjob for `https://YOUR-APP.onrender.com/` every **10 minutes**. Without it the free server sleeps and forgets the day's brief before you reply.

Go to <https://cron-job.org> (free) → Create cronjob:
- URL: `https://YOUR-APP.onrender.com/run?key=YOUR_RUN_SECRET`
- Schedule: every day at **07:00**, timezone **Asia/Karachi**

**Fully automatic posting:** add a second cronjob:
- URL: `https://YOUR-APP.onrender.com/autopost?key=YOUR_RUN_SECRET`
- Schedule: every day at **07:45**, timezone **Asia/Karachi**

If you haven't replied SKIP by then, it posts to Instagram on its own and sends you the link on WhatsApp. If you'd rather approve each post, leave this second cronjob out.

## Step 6: Test
- Open `https://YOUR-APP.onrender.com/run?key=YOUR_RUN_SECRET` in a browser.
- Within 2–4 minutes the preview should arrive on WhatsApp.
- Reply `EDIT: shorter points` to test revisions, then `OK` to post.

To change the slide design without any APIs, run `python test_slides.py` on your computer. It creates sample slides in `sample_slides/`.

## Troubleshooting
- **No WhatsApp message:** check Render → Logs. The most common causes are a wrong `OWNER_WHATSAPP` format or a template that hasn't been approved yet.
- **"Instagram posting failed":** the token is missing `instagram_content_publish`, or the Instagram account isn't Professional or isn't linked to the Page.
- **Model or tool errors:** set `CLAUDE_MODEL` to a current model name from Anthropic's docs. If Anthropic renames the web search tool version, update `WEB_SEARCH_TOOL`.
- **Moving from the test number to a real one:** add a real number in WhatsApp Manager, then update `WA_PHONE_NUMBER_ID`.
