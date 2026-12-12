// Voice interview over LiveKit. The library loads only when someone picks voice, so a missing or
// blocked package ends in the text fallback instead of breaking the page.
import type { VoiceSession } from "@/lib/api";

export interface Caption {
  id: string;
  who: "agent" | "you";
  text: string;
}

export interface VoiceHandlers {
  onCaption: (c: Caption) => void;
  /** The agent sent {"type": "card_ready"} on topic "interview". */
  onCardReady: () => void;
  /** The connection ended without the person asking for it. */
  onDropped: () => void;
}

export interface VoiceHandle {
  stop: () => void;
}

/** Joins the room and opens the mic. Throws when the library, the room or the mic is not available. */
export async function connectVoice(session: VoiceSession, h: VoiceHandlers): Promise<VoiceHandle> {
  const { Room, RoomEvent, Track } = await import("livekit-client");
  const room = new Room();
  const audio: HTMLMediaElement[] = [];
  let stopped = false;

  room.on(RoomEvent.TrackSubscribed, (track) => {
    if (track.kind !== Track.Kind.Audio) return;
    const el = track.attach();
    audio.push(el);
    document.body.appendChild(el);
  });
  room.on(RoomEvent.TranscriptionReceived, (segments, participant) => {
    for (const s of segments) {
      if (s.text.trim()) h.onCaption({ id: s.id, who: participant?.isLocal ? "you" : "agent", text: s.text });
    }
  });
  room.on(RoomEvent.DataReceived, (payload, _from, _kind, topic) => {
    if (topic !== "interview") return;
    try {
      if (JSON.parse(new TextDecoder().decode(payload))?.type === "card_ready") h.onCardReady();
    } catch {
      // not ours
    }
  });
  room.on(RoomEvent.Disconnected, () => {
    if (!stopped) h.onDropped();
  });

  const stop = () => {
    stopped = true;
    audio.forEach((el) => el.remove());
    void room.disconnect();
  };
  try {
    await room.connect(session.url, session.token);
    await room.localParticipant.setMicrophoneEnabled(true);
  } catch (e) {
    stop();
    throw e;
  }
  return { stop };
}
