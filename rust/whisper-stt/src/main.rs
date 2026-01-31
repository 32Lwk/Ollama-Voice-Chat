//! Whisper STT binary: reads raw 16kHz mono PCM (int16 LE) from stdin, outputs text to stdout.
//! Usage: whisper-stt [model_path] < raw_audio.pcm
use std::env;
use std::io::{self, Read, Write};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let model_path = env::args().nth(1).unwrap_or_else(|| {
        let home = env::var("HOME").unwrap_or_else(|_| ".".to_string());
        format!("{}/.cache/whisper/ggml-base.en.bin", home)
    });

    let mut stdin = io::stdin().lock();
    let mut pcm_data = Vec::new();
    stdin.read_to_end(&mut pcm_data)?;

    let samples: Vec<f32> = pcm_data
        .chunks_exact(2)
        .map(|c| {
            let v = i16::from_le_bytes([c[0], c[1]]);
            v as f32 / 32768.0
        })
        .collect();

    if samples.is_empty() {
        println!();
        return Ok(());
    }

    let params = whisper_rs::WhisperContextParameters::default();
    let ctx = whisper_rs::WhisperContext::new_with_params(&model_path, params)
        .map_err(|e| format!("Failed to load model: {}", e))?;
    let mut state = ctx.create_state()
        .map_err(|e| format!("Failed to create state: {}", e))?;

    let params = whisper_rs::FullParams::new(whisper_rs::SamplingStrategy::Greedy);
    state.full(&samples, params)
        .map_err(|e| format!("Transcription failed: {}", e))?;

    let num_segments = state.full_n_segments()
        .map_err(|e| format!("Failed to get segments: {}", e))?;

    for i in 0..num_segments {
        if let Ok(text) = state.full_get_segment_text(i) {
            let t = text.trim();
            if !t.is_empty() {
                if i > 0 {
                    print!(" ");
                }
                print!("{}", t);
            }
        }
    }
    println!();
    io::stdout().flush()?;
    Ok(())
}
