# Make a stiff animation feel real

```
Rework the movement in [FILE]. Keep the content and layout.
- Springs instead of fixed easing (start near stiffness 180, damping 14, mass 1): overshoot a little, then settle.
- A small wind-up before big moves. Parts trail and settle late. Curved paths. Slight squash on impact.
- Stagger groups by 2 to 4 frames. Blur fast moves in the direction they travel. Shadows follow the object.
- Nothing linear and no dead stops.
Match the feel of [REFERENCE]. Only move and scale things, so it stays smooth. Show me before and after at the same 4 moments.
```
