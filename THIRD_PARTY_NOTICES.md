# Third-party notices

Written at the site stage on 2026-12-09; later stages add to this file.

## Code and method

- MemoryAgentBench, https://github.com/HUST-AI-HYZ/MemoryAgentBench at commit 538026089d1a8a8eff05121d0db89b388f360eba, MIT licence, Copyright 2026 Yuanzhe Hu. The long-context agent, the BM25 agent, the sentence chunker, the in-context-learning templates and the exact-match scorer are reimplemented in src/mab_ttl.py from that code; no upstream file is copied verbatim.

## Data

- ai-hyz/MemoryAgentBench on Hugging Face, revision 7ea066982b140a19337e17e60d45d4076e042faf, Test_Time_Learning split. The dataset card says MIT and the paper says CC BY 4.0; the source corpora (BANKING77, CLINC150) keep their own terms. website/public/data.json carries question texts, visible example texts and model outputs from this split and the local run.

## Website

- Epilogue, by Tyler Finck and ETC, SIL Open Font License 1.1 (github.com/google/fonts/tree/main/ofl/epilogue), installed as @fontsource-variable/epilogue 5.3.1 and self-hosted in the built site.
- Spectral, by Production Type, SIL Open Font License 1.1 (github.com/google/fonts/tree/main/ofl/spectral), installed as @fontsource/spectral 5.3.1 and self-hosted in the built site.
- Lucide icons (arrow-right, download, play, pause, rotate-ccw, circle-exclamation-point) from lucide-static 1.68.0, ISC licence, inlined as SVG.
- tasteskill 2.5.1 by Leonxlnx (github.com/Leonxlnx/taste-skill), MIT licence (Copyright 2026 Leonxlnx). These files are unchanged copies of the kit's assets, listed in deployment/THIRD_PARTY_FILES.txt: website/public/assets/motion/motion.css, website/public/assets/motion/motion.js, website/public/assets/moments/moments.js, website/public/assets/moments/lib.js, website/public/assets/moments/word-highlight/moment.js, website/public/assets/moments/word-highlight/moment.css. website/public/assets/moments/word-highlight/meta.json comes from the same kit.
- unslop by Damir Sokolovsky (https://heydamir.design/unslop, @heydamir), CC BY 4.0: its nine-pass method, signs list and tokens guided the review recorded in website/UNSLOP_REVIEW.md. No unslop file is copied into the site.
- Vite and TypeScript (MIT, Apache-2.0) build the site; they are development dependencies and are not shipped.
