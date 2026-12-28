# WatchTalk watchOS App Canonical Specification

This root `SPEC.md` is the concise, strict-lintable contract for `WatchTalk/watchtalk-watchos`. The complete cross-repository narrative design remains in [docs/SPEC.md](docs/SPEC.md).

## Purpose & Scope

`watchtalk-watchos` is a standalone watchOS 26+ Swift 6 / SwiftUI application that places a CallKit VoIP call to a self-hosted `watchtalk-server` over WebSocket wire protocol version 1 (`wss://`). Because watchOS permits a live WebSocket only while an app holds an active call, `CallManager` owns the CallKit lifecycle for the full conversation.

Non-negotiable platform guarantees:

- No iOS companion app and no iPhone required in the network path.
- Zero third-party Swift dependencies.
- Zero model-provider API keys stored on the Watch; the app holds only its server bearer token and optional tunnel headers.
- Server-agnostic wire contract: STT, LLM, TTS, and profile changes (`local`, `eluvix`, `fake`) happen exclusively on the server.

## Anti-Erosion & Module Boundaries

- **`WatchTalk/Call/` (`CallManager`):** Single owner of `CXProvider` and `CXCallController` state transitions (`.idle`, `.connecting`, `.active`, `.ending`).
- **`WatchTalk/Audio/` (`AudioEngine`, `OpusCodec`, `UplinkConverter`, `PlaybackQueue`):** Manages `AVAudioSession`, voice-processed microphone capture (16 kHz mono uplink), Opus 20 ms framing (with `pcm_s16le` fallback), and 24 kHz mono downlink playback with immediate barge-in flush.
- **`WatchTalk/Protocol/` (`WireAudioFormat`, `WireMessages`):** Pure `Codable` / `Sendable` wire-protocol v1 definitions enforcing `maxTextByteCount = 16_384`, `CloseCode.normal = 1000`, and `CloseCode.messageTooBig = 1009`.
- **`WatchTalk/Session/` (`FailoverSocket`, `AgentSocket`, `DirectSocket`, `SessionController`, `ServerConfiguration`):** Opens WebSocket connections across candidate paths and keeps the first healthy upgrade, tracks resume tokens across dropped links, and keeps tokens out of URLs, logs, and control payloads.
- **Function discipline:** Protocol coders, socket failover helpers, and audio converters remain isolated, `Sendable`, and unit-testable under `WatchTalkTests/`.

## Edge & Error Cases

- **Authentication rejection:** HTTP `401`, `403`, or `429` on WebSocket upgrade terminates the call with `"Server rejected the token"`. Other non-`101` status codes or transport errors report `"Server unreachable"`.
- **Oversized wire frame:** Any text message exceeding `16_384` bytes is rejected and closes the socket with code `1009` (`CloseCode.messageTooBig`).
- **Unsupported version or audio format:** Server close codes `4001` (`unsupported_protocol_version`) and `4002` (`unsupported_audio_format`) fail the call cleanly and tear down the CallKit session without retry loops.
- **Dropped connection & resume:** On transient disconnect, the Watch attempts session resume using `(session_id, token)` within the server's resume window; if rejected or expired, it ends the call cleanly.
- **Privacy & logging:** Bearer tokens, Access secrets, prompts, and audio buffers are never written to logs or sent inside JSON control messages.

## Worked Input/Output Examples

### Example 1: Negotiate Opus wire formats in `session.start`

**Input:**
`AudioFormats.opus` constructed from `WireAudioFormat.uplink` and `WireAudioFormat.downlink`.

**Expected Output:**
```json
{
  "uplink": { "encoding": "opus", "sampleRate": 16000, "channels": 1, "frameDurationMs": 20 },
  "downlink": { "encoding": "opus", "sampleRate": 24000, "channels": 1, "frameDurationMs": 20 }
}
```

### Example 2: Enforce maximum text frame size and close code

**Input:**
A WebSocket text payload of `16_385` UTF-8 bytes against `WireProtocol.maxTextByteCount` (`16_384`).

**Expected Output:**
Rejected as oversized; socket closes with WebSocket close code `1009` (`WireProtocol.CloseCode.messageTooBig`).

### Example 3: Run WatchTalk unit test target (macOS/Xcode)

**Command:**
```bash
xcodebuild test -project WatchTalk.xcodeproj -scheme WatchTalk -destination 'platform=watchOS Simulator,name=Apple Watch Series 11 (46mm)'
```

**Expected Output:**
`TEST SUCCEEDED` covering `WireAudioFormatTests`, `OpusCodecTests`, `FailoverSocketTests`, `SessionControllerTests`, and `ServerConfigurationTests`.

**Exit code:** `0`
