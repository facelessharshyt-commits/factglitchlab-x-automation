import os
import json
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from pathlib import Path

API_KEY = os.environ["BUFFER_API_KEY"]
CHANNEL_ID = "6b0d70878541f09ecbf571a6"

RSS_URL = (
    "https://factglitchlab.blogspot.com"
    "/feeds/posts/default?alt=rss"
)

STATE = Path("published.json")
IST = timezone(timedelta(hours=5, minutes=30))
today = datetime.now(IST).date().isoformat()

history = json.loads(STATE.read_text()) if STATE.exists() else {}

daily_count = sum(
    date == today for date in history.values()
)

def publish(text):
    query = """
    mutation {
      createPost(input: {
        text: %s
        channelId: %s
        schedulingType: automatic
        mode: shareNow
      }) {
        ... on PostActionSuccess {
          post {
            id
            status
          }
        }
        ... on MutationError {
          message
        }
      }
    }
    """ % (json.dumps(text), json.dumps(CHANNEL_ID))

    request = urllib.request.Request(
        "https://api.buffer.com",
        data=json.dumps({"query": query}).encode(),
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)

    post = result.get("data", {}).get("createPost", {})

    if result.get("errors") or not post.get("post"):
        raise RuntimeError(result)

    return post["post"]

if daily_count >= 3:
    print("Daily limit reached.")
    exit()

with urllib.request.urlopen(RSS_URL, timeout=30) as response:
    root = ET.fromstring(response.read())

articles = root.findall("./channel/item")

for article in articles:
    title = article.findtext("title", "").strip()
    link = article.findtext("link", "").strip()

    if not title or not link or link in history:
        continue

    tweet = (
        f"{title[:190]}\n\n"
        f"Discover the full story 👇\n"
        f"{link}\n\n"
        "#Facts #DidYouKnow"
    )

    post = publish(tweet)

    history[link] = today
    STATE.write_text(json.dumps(history, indent=2))

    print("Submitted:", title)
    print("Buffer status:", post["status"])
    break
else:
    print("No unpublished articles found.")
