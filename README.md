# saas-donutbot

Puts people from a Slack channel into random groups of 3 or 4 every 2 weeks, starts a group chat for each group, and posts the list of groups in the channel (the app must be invited to it). Its automated with GitHub Actions, so there is no server to manage.

## Setup

1. Create a Slack app at https://api.slack.com/apps.
2. Add these bot scopes: `channels:read`, `users:read`, `chat:write`, `mpim:write`, `im:write` (plus `groups:read` for a private channel).
3. Install the app to your workspace and invite it to the channel.
4. In this repository, go to Settings > Secrets and variables > Actions and add:
   - Secret `SLACK_BOT_TOKEN`: the bot token (starts with `xoxb-`)
   - Variable `SLACK_CHANNEL_ID`: the channel's ID

Never put the token in a file.

## Test

Go to Actions > saas-donutbot > Run workflow and leave "Test only" ticked. It shows the group sizes and sends nothing. Unticking it sends messages right away.

## Schedule

Once set up, it runs on its own on Mondays at 9:00 AM Pacific time (it follows daylight saving), every other week, starting January 4, 2027.

## Changing things

Edit `bot.py`:

- `GROUP_SIZE`: the largest group size (at 4, groups are 3 or 4; exactly 5 people stay as one group, and 2 as a pair)
- `FIRST_ROUND`: a Monday to count the 2-week cycle from
- `MESSAGE`: what each group receives

The day and time are set in `.github/workflows/coffee.yml`.

## If something breaks

Open the failed run under Actions to see the error.

## Repeat groups

Past groups are saved in `history.json` (Slack member IDs), which appears after the first round. The bot picks the split with the fewest repeat pairs, counting recent rounds more. People can join or leave at any time. Some repeats can still happen. Delete the file to start over, for example at the start of a semester.

The workflow commits `history.json` to the repository it runs in. Run the bot from a private repository, because in a public one anyone can see the member IDs, the groups and the run logs.
