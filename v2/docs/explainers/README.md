# Explainers

Diagrams that explain how the pixel works and why the design is what it is, in the
order they came up.

| diagram | what it explains |
|---|---|
| [How the coil flips a dot](how-the-coil-flips.png) | The electromagnet is a magnet whose poles swap when the current reverses. Its iron core holds the nearest magnet with the power off, which is the latch. |
| [The octagon's stop groove](octagon-stop-groove.png) | The first rotor's end stop: a pin on the frame rode in a curved groove in the rotor's end. It proved too shallow to stop the rotor rocking (decision 40). |
| [Idea: a hinged flap](flap-idea.png) | The design we chose: a flap half a cell wide turns over like a page and lies flat on a two-colour base either way. The base itself is the stop. |
| [Idea: a rotor that sits down](seated-rotor-idea.png) | The alternative: a deep rotor with two flats whose axle drops in a short slot, so it sits on a face. The review found its coil has to overpower the magnet's whole pull, which leaves a narrow working range (decision 41). |
| [How commercial flip discs do it](commercial-flip-discs.png) | A thin disc needs a wound U-shaped core whose prongs carry the coil's pull to the disc. An off-the-shelf drum coil has no prongs, so a thin disc on a centre axle sits too far from it. |

## Regenerate

Each diagram is drawn by its own script as an HTML page, then rendered at 2x with the
pre-installed Playwright browser:

```
cd docs/explainers
python3 flap-idea.py && node render.js flap-idea.html flap-idea.png && rm flap-idea.html
```

The stop-groove diagram has no script here: it was drawn once, for the octagon, and the
octagon is no longer the design.
