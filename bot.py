import json, os, random, time, urllib.parse, urllib.request
from datetime import date
from itertools import combinations

GROUP_SIZE = 4
FIRST_ROUND = date(2026, 12, 21)  # a Monday; rounds repeat every 2 weeks
MESSAGE = "Hi all! You're this round's coffee group. Find a time to meet in the next 2 weeks."
HISTORY_FILE = "history.json"  # past groups, saved by the workflow
TRIES = 2000  # random splits to compare each round


def slack(method, **params):
    request = urllib.request.Request(
        "https://slack.com/api/" + method,
        data=urllib.parse.urlencode(params).encode(),
        headers={"Authorization": "Bearer " + os.environ["SLACK_BOT_TOKEN"]},
    )
    while True:
        try:
            with urllib.request.urlopen(request) as response:
                result = json.load(response)
            break
        except urllib.error.HTTPError as error:
            if error.code != 429:
                raise
            time.sleep(int(error.headers.get("Retry-After", 30)))
    if not result["ok"]:
        raise SystemExit(f"Slack error from {method}: {result['error']}")
    return result


def channel_people(channel):
    ids, cursor = [], ""
    while True:
        page = slack("conversations.members", channel=channel, limit=200, cursor=cursor)
        ids += page["members"]
        cursor = page.get("response_metadata", {}).get("next_cursor", "")
        if not cursor:
            break
    people = []
    for user_id in ids:
        user = slack("users.info", user=user_id)["user"]
        if not user["is_bot"] and not user["deleted"]:
            people.append(user_id)
    return people


def load_history():
    if not os.path.exists(HISTORY_FILE):
        return []
    with open(HISTORY_FILE) as file:
        return json.load(file)


def save_history(history):
    with open(HISTORY_FILE, "w") as file:
        json.dump(history[-26:], file, indent=1)


def make_groups(people, history=(), size=GROUP_SIZE):
    """Try many random splits and keep the one with the fewest repeat pairs.

    Recent rounds count more than old ones. People who left are never picked,
    and people who just joined have no history yet.
    """
    costs = {}
    for age, past_round in enumerate(reversed(history)):
        for group in past_round["groups"]:
            for pair in combinations(sorted(group), 2):
                costs[pair] = costs.get(pair, 0) + 1 / (age + 1)

    # Fewest groups of at most 4, which gives 3s and 4s. 5 people can't split that way.
    count = 1 if len(people) == 5 else max(1, -(-len(people) // size))

    def split():
        shuffled = random.sample(people, len(people))
        return [shuffled[i::count] for i in range(count)]

    def repeats(groups):
        return sum(costs.get(pair, 0) for g in groups for pair in combinations(sorted(g), 2))

    return min((split() for _ in range(TRIES)), key=repeats)


def main():
    if not os.environ.get("SLACK_BOT_TOKEN") or not os.environ.get("SLACK_CHANNEL_ID"):
        print("Slack token or channel ID not set yet. Nothing sent.")
        return
    dry_run = os.environ.get("DRY_RUN") == "true"
    days = (date.today() - FIRST_ROUND).days
    manual = os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch"  # Run workflow button
    if not dry_run and not manual and (days < 0 or days % 14 >= 7):
        print("Not a matching week. Nothing sent.")
        return
    people = channel_people(os.environ["SLACK_CHANNEL_ID"])
    if len(people) < 2:
        print("Fewer than 2 people in the channel. Nothing sent.")
        return
    history = load_history()
    groups = make_groups(people, history)
    print("Group sizes:", [len(g) for g in groups])
    if dry_run:
        print("Test run. Nothing sent.")
        return
    this_round = {"date": date.today().isoformat(), "groups": []}
    history.append(this_round)
    for group in groups:
        chat = slack("conversations.open", users=",".join(group))["channel"]["id"]
        slack("chat.postMessage", channel=chat, text=MESSAGE)
        this_round["groups"].append(group)
        save_history(history)  # saved as we go, in case a later send fails
        time.sleep(1)

    lines = [f"Group {n}: " + ", ".join(f"<@{user}>" for user in group) for n, group in enumerate(groups, 1)]
    slack("chat.postMessage", channel=os.environ["SLACK_CHANNEL_ID"], text="This round's coffee groups:\n" + "\n".join(lines))


if __name__ == "__main__":
    main()
