# netbench

UDP load tester + Discord bot remote trigger.

## setup

```bash
cp .env.example .env
# fill in BOT_TOKEN and AUTHORIZED_USER_ID
pip install -r requirements.txt
python bot.py
```

## commands

| command | action |
|---|---|
| `!sh <cmd>` | run shell command on host |
| `!bench <host> <port> <duration> <workers>` | trigger udp flood |
| `!ping` | latency check |

## railway deploy

1. push repo to github
2. railway.app → new project → deploy from github
3. add env vars: BOT_TOKEN, AUTHORIZED_USER_ID
4. done
