# VeriClaim sample uploads

Start the app with `./run-vericlaim.sh` from the project root. Open [New Claim](http://localhost:5173/claims/new) and submit each sample separately. Enter the values below and attach the files listed in the **Files to attach** column. For the web form, `claim.json` is a reference for the form fields. For the API, send its JSON as the multipart `claim` field and send the attachments as `files`.

| Folder | Policy ID | Incident date | Type | Description | Amount (EUR) | Files to attach |
| --- | --- | --- | --- | --- | ---: | --- |
| [01-photo-and-estimate](01-photo-and-estimate/) | `POL-SYN-AUTO-001` | `2026-11-17` | Collision | Side impact damaged the front passenger door and window. | 1850 | `damaged-car-door.jpg`, `repair-estimate.txt` |
| [02-missing-estimate](02-missing-estimate/) | `POL-SYN-AUTO-002` | `2026-11-20` | Collision | Front impact at low speed. | 4200 | `damage-front-bumper.svg` |
| [03-mechanical-failure](03-mechanical-failure/) | `POL-SYN-AUTO-004` | `2026-11-28` | Mechanical failure (*Panne mécanique*) | Engine failure without a collision. | 3100 | `repair-estimate.txt` |

## Results to look for

1. **Photo and estimate.** In **Preuves**, look for `ev-image-damaged-car-door`. YOLO detected damage with 0.41 confidence when verified locally. The claim went to human review with no missing attachments.
2. **Missing estimate.** The claim goes to human review and `repair_estimate` appears under **Pièces manquantes**.
3. **Mechanical failure.** The app shows **Non couvert** with clause `C-02`. The missing photo also appears because this sample has only an estimate.

All claim details and repair estimates are fictional. The photo in sample 01 is the public domain [Damaged car door.jpg by Garitzko](https://commons.wikimedia.org/wiki/File:Damaged_car_door.jpg).
