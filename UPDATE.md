# DrillPath — Midland Basin realism addendum

**Purpose:** A prioritized extension to DESIGN.md for a research-informed, synthetic horizontal-well planning demo. Preserve the existing working demo before changing its geometry. None of the values below are a field-ready design, real survey, cost estimate, or recommendation to operate a well.

## 1. Scenario identity and sources

Use the name `midland-wolfcamp-b-synthetic`. Surface: flat to gently rolling arid West Texas terrain, sparse scrub, rectangular gravel pad, lease road, a rig and two optional offset wells. Subsurface: layered Permian sedimentary rock with a target in Wolfcamp B, not a cavern of liquid oil. Use a thin landing window within the bench, and a gently dipping structure. HFTS-1 in Reagan County provides a real research precedent, but do not label this fictional model as that field or claim the actual HFTS landing depths are these numbers. HFTS-1 studied north-to-south horizontal wells in Upper/Middle Wolfcamp intervals, roughly 10,000 ft long, in a staggered pattern.

References:
- EIA Wolfcamp maps and bench descriptions: https://www.eia.gov/todayinenergy/detail.php?id=46016
- EIA Spraberry: https://www.eia.gov/todayinenergy/detail.php?id=53059
- UT Bureau of Economic Geology, Wolfberry lithofacies: https://www.beg.utexas.edu/node/830
- HFTS-1 field study: https://www.mdpi.com/1996-1073/14/24/8328
- Midland Basin stratigraphic framework: https://www.searchanddiscovery.com/abstracts/html/2019/dallas-90343/abstracts/2019.PS.29.html
- Halliburton COMPASS: https://www.halliburton.com/en/products/engineers-desktop-suite/compass-software
- SLB directional drilling: https://www.slb.com/resource-library/oilfield-review/defining-series/defining-directional-drilling
- Directional survey formulas: https://romanshor.github.io/Introduction-to-Drilling-Engineering/main/chapters/chapter12_dd_calculations.html
- HFTS well spacing: https://onepetro.org/URTECONF/proceedings-abstract/18URTC/18URTC/D033S058R002/156999
- SLB log interpretation: https://www.slb.com/resource-library/oilfield-review/defining-series/defining-log-interpretation
- RRC public GIS: https://gis.rrc.texas.gov/
- RRC casing rules overview: https://www.rrc.texas.gov/oil-and-gas/compliance-enforcement/rule-13-geologic-formation-info/summary-of-amendments-to-rule-13/

## 2. Synthetic formation model

The following table is a deliberately invented, internally ordered scenario using real regional formation names. It is not a measured stratigraphic column. Depths are TVD below the synthetic ground datum, in feet, at a reference location. Names/ordering follow a simplified regional stratigraphy. Actual tops and lithologies vary. Internally either convert these inputs to meters once (retain existing API) or migrate all lengths and curvature units consistently.

| Interval | Top ft | Base ft | Dominant visual lithology (simplified) |
|---|---:|---:|---|
| Composite overburden | 0 | 5000 | mixed sedimentary cover, sandstone/carbonates/evaporites |
| Clear Fork | 5000 | 6500 | carbonate-rich beds |
| Upper Spraberry | 6500 | 6850 | fine sandstone/siltstone and mudrock |
| Middle Spraberry | 6850 | 7200 | mudrock with siltstone beds |
| Lower Spraberry | 7200 | 7550 | fine sandstone and siltstone with shale |
| Middle Leonard | 7550 | 7750 | calcareous mudrock |
| Dean | 7750 | 7900 | fine sandstone/siltstone |
| Wolfcamp A | 7900 | 8250 | organic-rich mudrock and carbonate beds |
| Wolfcamp B | 8250 | 8750 | mixed organic-rich mudrock and carbonate beds |
| Wolfcamp C | 8750 | 9350 | mixed mudrock/carbonate |
| Wolfcamp D (Cline) | 9350 | 9900 | organic-rich mudrock |

Target a fictional 60-ft landing window centered on 8500 ft TVD at reference origin; use the same smooth structure offset for all horizons initially, e.g. `offsetFt = 0.004*northFt + 12*sin(2*pi*eastFt/8000)` in local coordinates centered at the reference. This changes local formation tops and landing depth, preserves stratigraphic order, and provides a meaningful in-zone computation. The formula is synthetic. Do not imply measured dip or field geometry. Use a laterally bounded synthetic carbonate-rich bed as the costly feature, not granite; assign demonstration cost indices rather than real drillability from rock labels. A full-width layer cannot be avoided by sideways movement; the bounded high-cost feature must be integrated with actual candidate geometry and validated. A vertical exaggeration mode must be labeled and must never affect the calculations.

## 3. Trajectory upgrade

Prioritize realistic profile geometry over random curves: vertical section, KOP, build section, landing/heel, lateral, toe/TD. An optional tangent/hold before landing or gradual azimuth change is acceptable only if smooth and evaluated. A drill cannot turn sharply or freely steer around arbitrary obstacles like a robot. Do not claim global optimality. Keep the existing bounded candidate search as fallback. Replace Bézier geometry with constant-curvature arcs where practical; otherwise report curvature computed from sampled curve tangents and label it a geometric approximation. Never call a Bézier curve the minimum curvature method.

Illustrative baseline: target TVD 8500 ft, 8 degrees/100 ft build rate, horizontal lateral 7500 ft. For constant azimuth and 0-to-90 degree circular build, R = 18000/(pi*8) = 716.2 ft; KOP = 8500-R = 7783.8 ft; build MD = 1125 ft; heel MD = 8908.8 ft; toe MD = 16408.8 ft. These values describe only the simple flat reference profile, not a certified drilling program or the geometry of every alternative. For dipping target, resolve actual landing via candidate geometry and reject if not in window. A lower allowable DLS can require earlier kickoff and greater lateral departure. Do not simply increase curvature to make paths look interesting.

Create survey stations with MD, inclination, azimuth (clockwise from north), TVD, northing, easting and DLS in degrees/100 ft. If generating stations as input, use minimum-curvature interpolation to compute positions. With unit direction vectors u and v, beta=acos(clamp(dot(u,v),-1,1)) in radians; RF=2*tan(beta/2)/beta with straight limit 1; displacement=(deltaMD/2)*RF*(u+v). DLS=degrees(beta)*100/deltaMD_ft. For existing parametric curves, compute tangents and compare reconstructed station positions to original path; do not silently replace metric geometry. Use `MD` for distance traveled and `TVD` for vertical depth. Use foot units in UI for US scenario; if backend meters, DLS per 100 ft = DLS per 30 m * 30.48/30.

## 4. Realistic decision support

Show cost index, MD, TVD, heel MD, KOP, lateral length, maximum DLS, footage through high-cost bed, and footage inside target window. Calculate `% lateral in zone = lateral length in window / total lateral length * 100`; show both absolute feet and percentage. Count only the lateral for this metric, not the vertical penetration through target. Reservoir contact is a proxy, not oil produced or EUR. Reject geometrically invalid routes before ranking. Clearly distinguish hard constraints, synthetic cost rates, and user preference weights. A longer route with more contact should not be called worse simply for its length; display incremental cost per additional in-zone foot if useful. Compare same target window and disclose different endpoints. For equal drilling scope, hold toe station/lateral target length fixed within tolerance or show different lengths prominently.

Add an optional offset well with a fixed demo exclusion corridor. Compute minimum 3D segment-to-segment centerline distance, return closest points and MD, show a warning on the path. Label geometric clearance only; professional anti-collision analysis includes survey-position uncertainty, well dimensions and applicable separation rules. Do not label a fixed distance or spacing as certified safe. HFTS-1's approximately 660 ft same-bench spacing is a documented example, not a recommendation. Multiple candidate paths are alternatives for one well; they are not simultaneous neighboring wells.

## 5. Professional UI details

- 3D orbit view plus synchronized vertical section (TVD vs departure) and plan view (northing/easting). North arrow, scale, depth grid and target-window legend.
- Click path to see station table and KOP/heel/toe. Use actual arc geometry for rendering. Mark existing wells gray, alternatives colored. Enlarged tube radius for visibility must be labeled schematic.
- Layer visibility/slicing; highlight selected formation. Render pay as translucent colored rock band, not a black oil pool. Use stratigraphic textures and thin bedding rather than thick rainbow slabs alone.
- Show DLS versus MD and target window occupancy. Optional synthetic gamma-ray log in API units correlated to facies, clearly labeled simulated; do not use it to estimate oil or claim that high gamma ray always means non-pay.
- Optional casing schematic with surface/intermediate/production strings and casing shoes. No invented regulatory depth or casing recommendation. Real Texas groundwater protection depth is site-specific.
- Include scenario source panel: regional sources vs fictional parameters; do not copy proprietary datasets or branding.

## 6. Implementation priority for today

1. Preserve working default and add scenario selection; do not delete existing verified fixture.
2. Add named stratigraphy + thin target window + surface scene. Verify geometry and metric classification share the same scenario data.
3. Add KOP, heel, toe and MD/TVD display; add DLS units and validation. If time allows replace build geometry with arcs and survey computation.
4. Add vertical section, plan view, in-zone footage and percentages. Recompute candidates and confirm the alternatives are distinct. If not, show fewer honestly and retune fictional cost bed or candidate family; never hardcode result metrics.
5. Optional offset-well clearance and gamma-ray track only if core demo works.
6. Test straight station (RF=1), azimuth wrapping, circular 90-degree build, formation ordering, target boundary crossings, unit conversion, and objective changes. Record actual test results. Avoid reusing DESIGN.md's original numeric fixture for the new scenario; it is a different model.

## 7. Interview positioning

“I researched the Midland Basin and learned that horizontal development targets stacked benches, not an underground pool. I modeled a synthetic Wolfcamp B landing window, compared candidate well paths on geometry and geological cost, and measured in-zone lateral footage. I also considered dogleg severity because drilling trajectories have turning constraints that differ from robot navigation. It is an AI-assisted geometric decision-support proof of concept, not a validated drilling model.”
