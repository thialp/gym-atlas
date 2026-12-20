# Equipment illustration style guide

This guide covers the drawings Gym Atlas shows when someone taps "see the machine". There is one drawing per equipment type in data/reference/dim_equipment_type.csv. Every drawing is our own work, generic and brandless. The files are in data/reference/images/equipment/, so the data license of this repository covers them: CC BY 4.0, see DATA_LICENSE.

## What a drawing is for

A beginner should be able to match the drawing to a machine on the gym floor. The drawing shows the generic type, not a product. It must read at 120 px on a phone and look good at 512 px.

## Originality rules

- Draw from the general shape of the type as it appears in any gym. Do not trace or copy a manufacturer photo, catalog drawing or manual diagram.
- No logos, brand names, model names, printed labels or text of any kind.
- No signature product design. If a shape would let someone name the maker, simplify it until it would not.
- No people. Leave the space where the user sits or stands clear, so a later pass can add a ghost figure.

## Canvas

- SVG, viewBox "0 0 512 512", transparent background, no width or height attributes.
- Floor line at y = 432. Feet and base rails sit on it.
- Keep the machine inside x 40 to 472 and y 40 to 446. Scale the machine so its longest side fills most of that box.
- Each file starts with a title element holding the plain name of the type.

## View

Every type uses the same view: a side view with a small turn toward the viewer.

- The long axis of the machine runs left to right.
- The place where the user sits, stands or lies is on the left. The weight stack, motor or main tower is on the right.
- Depth runs up and to the right. A part on the far side is the near part moved by about (+24, -14) and drawn in the frame shade color, behind the near part.
- Cross feet are short lines along the depth direction, for example from (96, 442) to (132, 422). They are the main cue that the machine has depth.
- Wide parts that face the user, such as a lat bar or a pair of cable towers, are drawn across the canvas so their shape is clear.

## Lines

- Frame tubes are stroked lines, not outlined shapes. Main tubes are 16 wide, secondary tubes 12 to 14, small links 10.
- Round caps and round joins everywhere.
- Cables are 4 wide in the frame shade color.
- Guide rods are 5 wide in the frame shade color.
- No outlines around filled shapes. Nothing thinner than 2.

## Palette

The same eight colors (seven plus the shadow) are used on light and dark backgrounds. They were checked on white and on #1a1a1a.

| Role | Color | Used for |
| --- | --- | --- |
| Frame | #8792A5 | tubes, housings, base rails |
| Frame shade | #667187 | far-side parts, undersides, cables, guide rods, pulleys, consoles |
| Pad | #465268 | seats, back pads, rollers, belts |
| Pad highlight | #7482A0 | one stripe along the lit edge of each pad |
| Weight | #4D586C | weight stack plates, weight plates, dumbbell heads |
| Light | #D8DEE8 | plate slits, screens, pin holes, pulley centers |
| Accent | #F06A1F | parts the user grips, pushes with the feet, or sets |
| Shadow | #7A8496 at 28% opacity | floor shadow only |

Do not add colors. Do not use pure black or pure white, because one of them vanishes on each background.

## Accent rule

The accent color marks what the user's hands and feet do and what the user adjusts.

- Handles, bars, grips and handrails.
- Foot plates, steps and pedals.
- The selector pin in the weight stack.
- Adjustment points: a dot of radius 7 on a seat post, a pulley carriage, a pop pin.

Paired handles: draw the near handle in full. Draw the far-side handle only when its accent part clears the near one by at least 16. Otherwise leave it out.

Pads the body rests on (seat, back pad, knee pad, rollers) stay in the pad color. If they were also accent, most machines would be mostly orange and the handles would stop standing out.

## Shading

- Flat fills only. No gradients, filters, blurs, masks or patterns.
- Light comes from the upper left. Each pad gets one highlight stripe, 5 wide, along its upper or left edge.
- Far-side parts use the frame shade color. That is the only shading on the frame.

## Floor shadow

One ellipse, drawn first: center (256, 446), vertical radius 20, horizontal radius 180 to 215 to match the footprint, fill #7A8496, opacity 0.28.

## Drawing order

1. Floor shadow.
2. Cross feet and far-side parts.
3. Weight stack.
4. Frame.
5. Cables and pulleys.
6. Pads.
7. Accent parts, so they are never covered.

## Shared parts

Use the same construction for these parts in every drawing. tools/parts.py holds them as small helpers.

- Weight stack: two guide rods, a plate block 64 wide with corner radius 5, light slits every 14, and an accent pin 7 wide that sticks out on the user's side.
- Pad: a line 22 to 30 wide in the pad color with round caps, plus the highlight stripe.
- Pulley: a circle of radius 10 to 13 in the frame shade color with a light center.
- Frame tube and cross foot: as described under "Lines" and "View".
- Adjustment holes: a light dashed line, 4 wide, dash pattern "1 13".
- Roller pad, weight plate on a horn, barbell, flywheel or fan wheel, console, pedal or step: see the docstrings in tools/parts.py and the demo renders in png/parts/.

## Files

- Name: `<equipment_type_id>.svg`, for example eqt_lat_pulldown.svg.
- Size: under 12 KB. The samples are 1.5 to 3 KB.
- Path data is written by hand with whole-number coordinates.
- No embedded raster images, no links to other files, no fonts, no scripts, no style elements. Use presentation attributes on groups.
- The file must be well-formed XML and render with rsvg-convert.

## Checks before a drawing is done

Render at 512 and 120 px on white and on #1a1a1a (tools/render.sh) and look at all four. At 120 px, someone who has seen gyms should name the type without the caption. Make a contact sheet with tools/contact.py.
