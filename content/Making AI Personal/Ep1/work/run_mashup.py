import os
import glob
import numpy as np
from moviepy import VideoFileClip, AudioFileClip, concatenate_videoclips
import moviepy.video.fx as vfx

def strip_silence_from_clip(video_clip, silence_threshold=0.03, chunk_size=0.05):
    """
    Advanced audio analysis function that scans the clip's audio track,
    detects dead air / unnatural pauses below the energy threshold,
    and slices out the silent gaps to keep pacing tight and snappy.
    """
    if video_clip.audio is None:
        return video_clip

    print(f"   🔍 Analyzing and stripping dead air / pauses...")
    fps = video_clip.fps or 30
    audio = video_clip.audio
    duration = audio.duration
    t = np.arange(0, duration, chunk_size)

    try:
        audio_arr = audio.to_soundarray(fps=22050)
        if len(audio_arr.shape) > 1:
            audio_arr = audio_arr.mean(axis=1) # Convert stereo to mono

        chunk_samples = int(22050 * chunk_size)

        active_subclips = []
        in_speech = False
        start_time = 0

        for i, time_point in enumerate(t):
            idx = int(time_point * 22050)
            end_idx = min(idx + chunk_samples, len(audio_arr))
            if idx >= len(audio_arr):
                break

            chunk = audio_arr[idx:end_idx]
            energy = np.sqrt(np.mean(chunk**2)) if len(chunk) > 0 else 0

            is_loud = energy > silence_threshold

            if is_loud and not in_speech:
                in_speech = True
                start_time = max(0, time_point - 0.1)
            elif not is_loud and in_speech:
                in_speech = False
                end_time = min(duration, time_point + 0.1)
                if (end_time - start_time) > 0.5:
                    active_subclips.append(video_clip.subclipped(start_time, end_time))

        if active_subclips:
            return concatenate_videoclips(active_subclips)
    except Exception as e:
        print(f"   ⚠️ Silence stripping fallback triggered due to: {e}")

    return video_clip

def process_video_mashup(
    input_folder: str,
    voiceover_path: str,
    output_path: str,
    target_resolution=(1080, 1920)
):
    print("🎬 Scanning input folder for video clips...")

    # Automatically find and sort files numerically (1_intro.mp4, 2_screenrecording.mp4, etc.)
    clip_paths = sorted(glob.glob(os.path.join(input_folder, "*.mp4")))

    # Filter out the voiceover file if it's sitting in the same directory
    clip_paths = [p for p in clip_paths if "voiceover" not in os.path.basename(p).lower()]

    if not clip_paths:
        raise FileNotFoundError(f"No numbered video .mp4 files found in {input_folder}")

    print(f"📁 Found {len(clip_paths)} clips in correct sequence:")
    for p in clip_paths:
        print(f"   - {os.path.basename(p)}")

    # 1. Load voiceover audio track
    print(f"\n🎙️ Loading voiceover track from: {voiceover_path}")
    if not os.path.exists(voiceover_path):
        raise FileNotFoundError(f"Voiceover file not found at: {voiceover_path}")

    vo_audio = AudioFileClip(voiceover_path)

    # 2. Process, clean silence, and format clips
    processed_clips = []
    for path in clip_paths:
        print(f"\nProcessing: {os.path.basename(path)}")
        clip = VideoFileClip(path)

        # Strip unnatural pauses/dead air
        clip = strip_silence_from_clip(clip)

        # Resize/Fit to vertical 9:16 short format (1080x1920)
        clip = clip.resized(height=target_resolution[1])
        processed_clips.append(clip)

    print("\n🔗 Stitching clips together sequentially...")
    final_video = concatenate_videoclips(processed_clips, method="compose")

    # 3. Synchronize total video length with the voiceover track duration
    if final_video.duration > vo_audio.duration:
        print(f"⏱️ Trimming final video to match voiceover duration ({vo_audio.duration:.2f}s)...")
        final_video = final_video.subclipped(0, vo_audio.duration)

    final_video = final_video.with_audio(vo_audio)

    # 4. Apply professional cinematic color grade tweak
    print("🎨 Applying professional color adjustment...")
    final_video = final_video.image_transform(lambda img: np.clip(img * 1.05, 0, 255).astype('uint8'))

    # 5. Render final output with universal Windows-compatible pixel format
    print(f"\n🚀 Rendering final polished video to: {output_path}")
    final_video.write_videofile(
        output_path,
        fps=30,
        codec="libx264",
        audio_codec="aac",
        bitrate="5M",
        preset="medium",
        pixel_format="yuv420p",  # <-- Fixes the Windows encoding error
        threads=4
    )
    print("✅ Done! Professional mashup rendered successfully.")


if __name__ == "__main__":
    EPISODE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    INPUT_DIR = os.path.join(EPISODE, "raw")
    VOICEOVER_FILE = os.path.join(INPUT_DIR, "voiceover_screenrecording.mp4")
    OUTPUT_FILE = os.path.join(EPISODE, "final", "Making_AI_Personal_Final_Render.mp4")
    
    process_video_mashup(INPUT_DIR, VOICEOVER_FILE, OUTPUT_FILE)