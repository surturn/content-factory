# Third-party sources

| Name | URL | Licence | Pinned at | Taken | Vetted |
|---|---|---|---|---|---|
| effects-skill | https://github.com/Dryxio/effects-skill | MIT | 033fae29602e5a8068266bceaa319482429f8d5b | scripts/cutout.py (BiRefNet loading adapted into fx/matte.py); src/ and tsconfig.json kept for reference, not imported | 2026-12-07, Claude |
| BiRefNet-portrait | https://huggingface.co/ZhengPeng7/BiRefNet-portrait | MIT | b6561965a70070d9143fd9e558f6ca3c481510db | model weights and remote code (scanned: no network or process calls) | 2026-12-07, Claude |
| MODNet | https://github.com/ZHKKKe/MODNet | Apache-2.0 | 28165a451e4610c9d77cfdf925a94610bb2810fb | code and weights in ~/.cache/factory-matte, comparison only (rejected: holes in clothing) | 2026-12-07, Claude |
| RobustVideoMatting | https://github.com/PeterL1n/RobustVideoMatting | GPL-3.0 | 53d74c6826735f01f4406b5ca9075eee27bec094 | code and weights in ~/.cache/factory-matte, comparison only, never copied into the factory | 2026-12-07, Claude |
| MediaPipe selfie segmenter | https://ai.google.dev/edge/mediapipe/solutions/vision/image_segmenter | Apache-2.0 | selfie_segmenter.tflite downloaded 2026-12-07 | model in ~/.cache/factory-matte, comparison only (rejected: ragged edges) | 2026-12-07, Claude |
| hyperframes | https://github.com/heygen-com/hyperframes | Apache-2.0 | 4ebbe83769dbb000e8343d904bf5c8675f87646c | torn-paper-rip and paper-collage-reveal components, kept as source; ported to Remotion in remotion/src/lab/paper.tsx (read; not run, no CDN scripts used) | 2026-12-07, Claude |
| ghost-editor | https://github.com/kurbaitaev/ghost-editor | MIT | 68584c7f4eb73690bb9f5b63c4039149222f16fc | scripts/gen_luts.py; portra400.cube generated with it and Spectral Film LUT 0.18.12 (MIT), in vendor/ghost-editor | 2026-12-11, Claude |
| Tabler Icons | https://github.com/tabler/tabler-icons | MIT | @tabler/icons 3.61.0 (npm) | 34 outline icons as SVG strings in fx-assets/icons.json, LICENSE and VERSION in vendor/tabler-icons; fetched by tools/make_icons.py | 2026-12-22, Claude |
| ffmpeg-skill | https://github.com/kajisho5/ffmpeg-skill | MIT | read 2026-12-11 | the HDR to SDR zscale and hable tone map chain in fx/pipeline.py, rewritten, no files copied | 2026-12-11, Claude |
