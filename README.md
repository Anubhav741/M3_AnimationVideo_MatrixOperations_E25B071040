# Matrices & Matrix Operations

**Anubhav Gupta · E25B071040**  
Linear Algebra and Calculus (M3) · Internal Assessment

This animation uses a campus fair budget to show what matrix entries mean and how addition, scalar multiplication and matrix multiplication answer different questions about the same supplies.

**Video status.** The five-minute MP4 is a silent cut for the student's voice-over. Before submitting, record narration, export the narrated version at 1920 × 1080 and replace `_Video.mp4` in this repository.

| File | Contents |
| --- | --- |
| [`_Video.mp4`](_Video.mp4) | 5:00 animation in 1080p MP4, ready for a voice-over |
| [`_Storyboard.pdf`](_Storyboard.pdf) | Six scenes with visuals, timestamps, narration cues and calculations |
| [`_Code/`](_Code/) | Python renderer, Pillow requirement and bundled font assets with license |

## Video timeline

| Time | Scene |
| --- | --- |
| 0:00–0:22 | Hook — Can two tables tell us what each booth will spend? |
| 0:22–1:06 | Read a matrix — rows, columns, dimensions and an entry |
| 1:06–1:58 | Visual intuition — add matching entries, then double each entry |
| 1:58–3:49 | Worked example — check dimensions and compute all four entries of the product |
| 3:49–4:31 | Interpretation — animate the cost comparison and total savings |
| 4:31–5:00 | Recap and credits |

## Reproduce the animation

Install Python 3.10 or newer and FFmpeg with its `libx264` encoder. From the repository root:

```sh
python -m pip install -r _Code/requirements.txt
python _Code/render.py --output _Video.mp4
```

The render command creates the silent animation at 1920 × 1080 and 30 fps. To preview the frame at 2:42, run `python _Code/render.py --frame 162 --output preview.png`.

## References and disclosure

- OpenStax, *College Algebra 2e*, [§7.5 Matrices and Matrix Operations](https://openstax.org/books/college-algebra-2e/pages/7-5-matrices-and-matrix-operations).
- OpenAI Codex assisted with concept planning, storyboard, visuals and animation code.
- The visuals are drawn by the Python renderer. The bundled Liberation Sans fonts include their [license](_Code/fonts/LICENSE_LIBERATION). There is no music.
