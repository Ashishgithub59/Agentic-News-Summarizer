# main.py
from dotenv import load_dotenv
import os
import requests
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import openai

# Load environment variables
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
NEWS_API_KEY = os.getenv("NEWS_API_KEY")
EMAIL_USER = os.getenv("EMAIL_USER")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")

# Set OpenAI API key
openai.api_key = OPENAI_API_KEY

# Function to load recipients from emails.txt
def load_recipients(filename="mails.txt"):
    """Load email addresses from a text file, one per line"""
    try:
        with open(filename, 'r') as f:
            emails = [line.strip() for line in f if line.strip() and '@' in line]
        
        if not emails:
            print(f"❌ {filename} is empty!")
            return []
        
        print(f"✅ Loaded {len(emails)} recipients from {filename}")
        return emails
        
    except FileNotFoundError:
        print(f"❌ {filename} not found! Please create mails.txt in the same folder.")
        return []

# Function to fetch India news in Hindi
def fetch_news(query="India", page_size=5):
    """Fetch news articles from NewsAPI in Hindi"""
    url = f"https://newsapi.org/v2/everything?q={query}&pageSize={page_size}&language=hi&sortBy=publishedAt&apiKey={NEWS_API_KEY}"
    try:
        response = requests.get(url)
        print(f"📡 NewsAPI Status: {response.status_code}")
        data = response.json()
        
        if response.status_code != 200:
            print(f"❌ NewsAPI Error: {data.get('message', 'Unknown error')}")
            return []
        
        articles = data.get("articles", [])
        news_list = []
        for article in articles:
            title = article.get("title")
            description = article.get("description")
            url = article.get("url")
            if title and description:  # Only add if both exist
                news_list.append({"title": title, "description": description, "url": url})
        return news_list
    except Exception as e:
        print(f"❌ Error fetching news: {e}")
        return []

# Function to summarize news using OpenAI
def summarize_news(text):
    """Summarize news article using OpenAI in Hindi"""
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a helpful assistant who summarizes news briefly in Hindi."},
                {"role": "user", "content": f"Summarize this news in Hindi in 2-3 lines:\n{text}"}
            ],
            max_tokens=150,
            temperature=0.7
        )
        summary = response['choices'][0]['message']['content'].strip()
        return summary
    except Exception as e:
        print(f"⚠️  OpenAI Error: {e}")
        return text[:200] + "..."  # fallback to first 200 chars

# Function to send email to ALL recipients at once
def send_email_to_all(recipients, subject, body):
    """Send one email to all recipients (they all see each other's emails)"""
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_USER
        msg['To'] = ', '.join(recipients)  # All emails in TO field
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        print(f"\n📧 Connecting to Gmail SMTP server...")
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(EMAIL_USER, EMAIL_PASSWORD)
        
        print(f"📤 Sending email to {len(recipients)} recipients...")
        server.send_message(msg, from_addr=EMAIL_USER, to_addrs=recipients)
        server.quit()
        
        print(f"✅ Email sent successfully to all {len(recipients)} recipients!")
        return True
        
    except Exception as e:
        print(f"❌ Email sending failed: {e}")
        return False

# Main workflow
def main():
    print("=" * 60)
    print("📰 NEWS EMAIL BOT STARTED")
    print("=" * 60)
    
    # Load recipients
    recipients = load_recipients(filename="mails.txt")
    if not recipients:
        print("\n❌ No recipients found. Exiting...")
        return
    
    print(f"\n📋 Recipients: {', '.join(recipients)}")
    
    # Fetch news
    print("\n🔍 Fetching latest India news in Hindi...")
    news_list = fetch_news(query="India", page_size=5)
    
    if not news_list:
        print("❌ No news found! Exiting...")
        return

    print(f"✅ Found {len(news_list)} articles\n")
    
    # Build email body
    email_body = "📰 आपका दैनिक भारत समाचार सारांश\n"
    email_body += "=" * 60 + "\n\n"
    
    for i, article in enumerate(news_list, 1):
        print(f"\n📄 Article {i}: {article['title'][:60]}...")
        
        # Summarize with OpenAI
        print("   🤖 Generating AI summary...")
        summary = summarize_news(article['description'] or article['title'])
        print(f"   ✅ Summary: {summary[:80]}...")
        
        email_body += f"{i}. {article['title']}\n"
        email_body += f"   📝 Summary: {summary}\n"
        email_body += f"   🔗 Read more: {article['url']}\n\n"
        email_body += "-" * 60 + "\n\n"
    
    email_body += "\n📌 यह एक स्वचालित दैनिक समाचार डाइजेस्ट है।\n"
    email_body += "💡 NewsAPI + OpenAI द्वारा संचालित\n"
    email_body += "👨‍💻 Ashish & Arnav द्वारा बनाया गया\n"

    # Send email to all recipients
    print("\n" + "=" * 60)
    send_email_to_all(recipients, subject="📰 दैनिक भारत समाचार सारांश | Created by Ashish & Arnav", body=email_body)
    print("=" * 60)
    print("\n✨ Done! Check your inbox.")

if __name__ == "__main__":
    main()