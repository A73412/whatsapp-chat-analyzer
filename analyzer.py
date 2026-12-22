import re, sys
from datetime import datetime
from collections import Counter
import numpy as np

def parse_chat(filename):
    # Handles: 12/04/24, 23:14 - Rahul: hi
    # And also: 21/12/26, 11:47 pm - Rahul: hi
    pattern = r'^(\d{1,2}/\d{1,2}/\d{2,4}),\s(\d{1,2}:\d{2}(?:\s?[ap]m)?)\s-\s(.*)$'
    messages = []
    system_count = 0

    with open(filename, encoding='utf-8') as f:
        for line in f:
            line = line.rstrip('\n')
            if not line.strip():
                continue
            m = re.match(pattern, line.strip(), re.IGNORECASE)
            if not m:
                # Continuation of previous multi-line message
                if messages:
                    messages[-1]['text'] += ' ' + line.strip()
                continue

            date_str, time_str, rest = m.groups()

            # a. SYSTEM MESSAGE: no sender colon
            if ': ' not in rest:
                system_count += 1
                continue

            sender, text = rest.split(': ', 1)
            sender, text = sender.strip(), text.strip()

            # Parse date - try 24h first, then 12h
            dt = None
            for fmt in ("%d/%m/%y %H:%M", "%d/%m/%Y %H:%M", "%d/%m/%y %I:%M %p", "%d/%m/%Y %I:%M %p"):
                try:
                    dt = datetime.strptime(f"{date_str} {time_str.upper()}", fmt)
                    break
                except:
                    pass
            if dt is None:
                system_count += 1
                continue

            # b & c. MEDIA / DELETED flags
            is_media = text == "<Media omitted>"
            is_deleted = text in ("This message was deleted", "You deleted this message")

            messages.append({
                'dt': dt, 'user': sender, 'text': text,
                'is_media': is_media, 'is_deleted': is_deleted
            })
    return messages, system_count

def bar(pct, width=20):
    filled = int(pct/100 * width)
    return '█'*filled + '░'*(width-filled)

def main():
    filename = sys.argv[1] if len(sys.argv)>1 else 'sample_chat.txt'
    msgs, system_count = parse_chat(filename)
    if not msgs:
        print("No messages parsed. Check format!"); return

    total = len(msgs)
    users = Counter(m['user'] for m in msgs)
    media_counts = Counter(m['user'] for m in msgs if m['is_media'])
    deleted_counts = Counter(m['user'] for m in msgs if m['is_deleted'])
    dates = [m['dt'] for m in msgs]

    print("\n" + "="*58)
    print("        📊 WHATSAPP GROUP PERSONALITY REPORT")
    print("="*58)

    print("\n[1] OVERVIEW")
    print(f"Total messages : {total:,}")
    print(f"Members        : {len(users)}")
    print(f"Period         : {min(dates).date()} to {max(dates).date()}")
    print(f"System messages: {system_count} (skipped)")
    print(f"Media shared   : {sum(media_counts.values())}")
    print(f"Deleted msgs   : {sum(deleted_counts.values())}")

    print("\n[2] 🏆 TOP SPAMMERS")
    for user, c in users.most_common():
        pct = c/total*100
        print(f"{user:<15} {c:>6} ({pct:4.1f}%) {bar(pct)} media:{media_counts[user]} deleted:{deleted_counts[user]}")

    print("\n[3] 🦉 NIGHT OWLS (12AM-5AM) / 🌅 EARLY BIRDS (5AM-9AM)")
    stats = {}
    for user, c in users.items():
        um = [m for m in msgs if m['user']==user]
        # Exclude media/deleted from length calculation
        text_msgs = [m for m in um if not m['is_media'] and not m['is_deleted']]
        night = len([m for m in um if m['dt'].hour < 5]) / c * 100
        early = len([m for m in um if 5 <= m['dt'].hour < 9]) / c * 100
        avg_words = np.mean([len(m['text'].split()) for m in text_msgs]) if text_msgs else 0
        emoji = len([m for m in text_msgs if any(ord(ch)>10000 for ch in m['text'])]) / len(text_msgs) * 100 if text_msgs else 0
        stats[user] = dict(night=night, early=early, avg_words=avg_words, emoji=emoji)
        print(f"{user:<15} Night {night:4.1f}% | Early {early:4.1f}%")

    print("\n[4] 👻 GHOST RANKING (least active)")
    for user, c in users.most_common()[::-1]:
        print(f"{user:<15} only {c} msgs ({c/total*100:.1f}%)")

    print("\n[5] 🔥 WHEN IS THE GROUP ALIVE?")
    hours = np.array([m['dt'].hour for m in msgs])
    hour_counts = np.bincount(hours, minlength=24)
    for h in range(24):
        print(f"{h:02d}:00 {hour_counts[h]:>5} {bar(hour_counts[h]/total*100,30)}")
    print(f"Peak chaos hour: {np.argmax(hour_counts)}:00")

    print("\n[6] 🗓️ ACTIVITY HEATMAP (Day x Hour)")
    heatmap = np.zeros((7,24), dtype=int)
    for m in msgs:
        heatmap[m['dt'].weekday(), m['dt'].hour] += 1
    days = ['Mon','Tue','Wed','Thu','Fri','Sat','Sun']
    print("     " + "".join(f"{h:3}" for h in range(24)))
    max_val = heatmap.max() or 1
    symbols = " .:-=+*#%@"
    for i, day in enumerate(days):
        row = "".join(f"{symbols[min(9,int(v/max_val*10))]:>3}" for v in heatmap[i])
        print(f"{day}  {row}")

    print("\n[7] 💬 WHAT DOES THIS GROUP TALK ABOUT?")
    stop = {'the','is','a','to','and','i','you','it','in','of','for','on','hai','kya','nahi','me','my','we','this','that'}
    words = []
    for m in msgs:
        if m['is_media'] or m['is_deleted']:
            continue  # excluded from word frequency
        for w in m['text'].lower().split():
            w = w.strip('.,!?')
            if w not in stop and len(w)>2 and w.isalpha():
                words.append(w)
    for w,c in Counter(words).most_common(10):
        print(f"{w:<15} {c} times")

    print("\n[8] 🎭 PERSONALITY ARCHETYPES")
    print("Rules: Night>35%=Night Owl | Share>25%=Spammer | AvgWords>12=Essay")
    print("       AvgWords<3=One-Word | Share<2%=Ghost | Emoji>30%=Emoji Reactor")
    print("       Media>30% of msgs=Media Spammer | Deleted>10%=Deleter\n")
    for user, c in users.most_common():
        s = stats[user]
        if media_counts[user]/c > 0.3: tag = "📸 The Media Spammer"
        elif deleted_counts[user]/c > 0.1: tag = "🗑️ The Deleter"
        elif s['night'] > 35: tag = "🦉 The Night Owl"
        elif c/total > 0.25: tag = "📢 The Spammer"
        elif s['avg_words'] > 12: tag = "📜 The Essay Writer"
        elif s['emoji'] > 30: tag = "😭 The Emoji Reactor"
        elif s['avg_words'] < 3: tag = "💀 The One-Word Killer"
        elif c/total < 0.02: tag = "👻 The Ghost"
        elif s['early'] > 25: tag = "🌅 The Early Bird"
        else: tag = "⚖️ The Normal One"
        print(f"{user:<15} -> {tag:<22} avg {s['avg_words']:.1f} words/msg")

    print("\n" + "="*58)
    print("Built with Python fundamentals + Regex + NumPy")
    print("="*58 + "\n")

if __name__ == "__main__":
    main()
