<p align="center">
  <img src="docs/images/voice-loop.webp" alt="The Watch streams your voice to a Pipecat pipeline on a Mac: speech to text, the agent, text to speech, and back to the Watch." width="860">
</p>

<h1 align="center">WatchTalk</h1>

<p align="center">
  <b>Call your own AI agent from your wrist.</b><br>
  It answers in about a second and a half, uses real tools, and runs on your Mac.
</p>

<p align="center">
  <a href="https://collierking.com/talks/watchtalk/">Talk</a> ·
  <a href="https://collierking.com/decks/watchtalk/">Slides</a> ·
  <a href="docs/SETUP.md">Setup</a> ·
  <a href="docs/SPEC.md">Design</a> ·
  <a href="https://github.com/WatchTalk/watchtalk-server">Server</a>
</p>

Cloud assistants are handy, but your data leaves your machines. WatchTalk
is a standalone Apple Watch app that places a call to a voice agent on
your own Mac: open models for listening, thinking and speaking, your own
tools, and no phone needed in your hand. It was shown at
[AIMUG](https://collierking.com/talks/watchtalk/) in December 2026.

This repository is the Watch app. The voice agent it calls is in
[watchtalk-server](https://github.com/WatchTalk/watchtalk-server).

## What it does

![Seven tools: weather, todos, meals, workouts, Wikipedia, chores and domain checks.](docs/images/what-it-does.webp)

- **Talk over it, and it stops.** Barge-in cancels the reply mid-word, and
  an optional voice check lets only your voice through.
- **It calls you, too.** A schedule, an alert or a script on the Mac rings
  the Watch; let it ring out and it leaves a voicemail.
- **It stays yours.** Every model runs on the Mac, with no hosted provider
  or API key. The Watch reaches it over your tailnet or a Cloudflare Tunnel
  behind Access.

## How it works

watchOS allows a live WebSocket only while an app is on a call, so the
Watch places one: a CallKit VoIP call to your agent.

![Start, CallKit call, audio session with echo cancellation, open wss, end.](docs/images/phone-call.webp)

On the Mac, a [Pipecat](https://github.com/pipecat-ai/pipecat) pipeline
turns your words into text, hands them to a LangChain agent with tools,
and speaks the reply as it streams back.

![About 1.4 seconds from your last word to its first, stage by stage.](docs/images/latency.webp)

The full design, for both the Watch app and the server, is in
[docs/SPEC.md](docs/SPEC.md).

## Setup

Seven steps; the details for each are in [docs/SETUP.md](docs/SETUP.md).

```text
[server] -> [Simulator] -> [route] -> [signing] -> [App Store Connect] -> [TestFlight] -> [Watch]
```

You need a Mac with Apple Silicon, Xcode 26.6, Python 3.13 with
[uv](https://docs.astral.sh/uv/), Node 22 with pnpm, and
[Ollama](https://ollama.com). For a real Watch, add the paired iPhone and
an Apple Developer Program membership.

1. **Run the server.** Clone [watchtalk-server](https://github.com/WatchTalk/watchtalk-server); profiles,
   models and tokens are in its [server/README.md](https://github.com/WatchTalk/watchtalk-server/blob/main/server/README.md).

   ```sh
   git clone https://github.com/WatchTalk/watchtalk-server.git
   cd watchtalk-server/server && uv sync --frozen && cp .env.example .env && uv run watchtalk-server
   ```

2. **Try it in the Simulator.** Open `WatchTalk.xcodeproj` and run the
   `WatchTalk` scheme; no signing needed
   ([details](docs/SETUP.md#2-build-and-test-in-the-simulator)).
3. **Give the Mac a `wss://` address** the Watch can reach: Tailscale
   through the iPhone, or a Cloudflare Tunnel that also works without it
   ([details](docs/SETUP.md#3-reach-the-mac-from-the-watch)).

   ![Route options: Tailscale via the iPhone, Cloudflare via the iPhone, Cloudflare direct.](docs/images/route-options.webp)

4. **Set up signing.** Copy `Config/Signing.local.xcconfig.example` to
   `Config/Signing.local.xcconfig` and fill in your team ID and a bundle
   ID prefix ([details](docs/SETUP.md#4-device-signing)).
5. **App Store Connect.** Create the app record (platform iOS, bundle ID
   `<prefix>.watchtalk`) and an API key for uploads
   ([details](docs/SETUP.md#5-app-store-connect)).
6. **TestFlight.** Commit, run `scripts/testflight-upload.sh`, and install
   from the TestFlight app on the iPhone; it lands on the Watch
   ([details](docs/SETUP.md#6-testflight)).

   ![Claude Code writes the Swift, Xcode builds it, App Store Connect and TestFlight deliver it to the Watch.](docs/images/testflight.webp)

7. **Point the Watch at your server.** Tap the gear, pick the route, and
   enter the URL and a token, or pre-fill them in a private build
   ([details](docs/SETUP.md#7-server-url-and-token)).

Then tap Start, or say "call WatchTalk".

## Watching it work

Every turn is traced in MLflow, and a web app on the Mac tracks each call
against its goals: does it answer, and how fast. Both are part of the
server: see its [web app](https://github.com/WatchTalk/watchtalk-server/blob/main/server/README.md#web-app) and
[agent traces](https://github.com/WatchTalk/watchtalk-server/blob/main/server/README.md#agent-traces-mlflow).

## Docs

| Doc | What's in it |
| --- | --- |
| [docs/SETUP.md](docs/SETUP.md) | Every setup step, entry points, layout |
| [Server README](https://github.com/WatchTalk/watchtalk-server/blob/main/server/README.md) | Server, profiles, tools, web app, routes |
| [docs/SPEC.md](docs/SPEC.md) | The design, protocol and decisions (both repos) |
| [docs/DEVICE_TESTING.md](docs/DEVICE_TESTING.md) | Checks on a physical Watch |
| [docs/RELEASING.md](docs/RELEASING.md) | Versions, changelogs, CI secrets |
| [THREAT-MODEL.md](THREAT-MODEL.md) | Threat model (both repos) |

## Releases

The Watch app is released with `/release` or `scripts/release.py`; see
[docs/RELEASING.md](docs/RELEASING.md).

## License

[MIT](LICENSE).
