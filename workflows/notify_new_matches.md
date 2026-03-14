# Multi-Channel Notifications

## Channels

### Desktop (always enabled)

Uses `plyer` library. No configuration needed. Rate-limited to 5 notifications per minute.

### Telegram (optional)

1. Create a bot: message `@BotFather` on Telegram, send `/newbot`, follow prompts
2. Copy the bot token
3. Get your chat ID: message `@userinfobot` on Telegram
4. Set in `.env`:
   ```
   TELEGRAM_BOT_TOKEN=your_bot_token_here
   TELEGRAM_CHAT_ID=your_chat_id_here
   ```

Telegram messages include: job title, budget, client summary, AI analysis summary (if available), and a direct link.

### Email (optional)

1. Set SMTP credentials in `.env`:
   ```
   SMTP_HOST=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USER=your_email@gmail.com
   SMTP_PASS=your_app_password
   SMTP_TO=recipient@email.com
   ```
2. For Gmail, use an [App Password](https://myaccount.google.com/apppasswords) (not your regular password)

Emails are HTML-formatted with job metadata, client intelligence, and AI analysis.

## Notification Threshold

Only jobs scoring above `RELEVANCE_SCORE_THRESHOLD` (default: 0.6) trigger notifications. Adjust in `.env`:

```
RELEVANCE_SCORE_THRESHOLD=0.5  # lower = more notifications
```

## Channel Independence

Each channel is independently toggleable. If a channel's config is missing or invalid, it's silently skipped. Desktop notifications are always attempted if `plyer` is installed.
