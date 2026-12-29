"""Rule-based agricultural recommendation knowledge base (Algorithm 6)."""

from __future__ import annotations

import re
from typing import Any, Dict, List

from config import DISCLAIMER_CHEMICAL, DISCLAIMER_SHORT


def _normalize_key(label: str) -> str:
    """Normalize a PlantVillage class folder/label string for reliable lookup."""
    s = label.strip().lower()
    s = s.replace("__", "___")
    s = re.sub(r"[^a-z0-9]+", "_", s)
    return s.strip("_")


def format_class_display(raw_label: str) -> tuple[str, str]:
    """Parse a PlantVillage label into human-readable (crop, disease) strings."""
    if "___" in raw_label:
        crop_raw, disease_raw = raw_label.split("___", 1)
    elif "__" in raw_label:
        crop_raw, disease_raw = raw_label.split("__", 1)
    else:
        crop_raw, disease_raw = "Crop", raw_label

    crop = crop_raw.replace("_", " ").replace(",", "").strip().title()
    disease = disease_raw.replace("_", " ").strip()
    disease = re.sub(r"\s+", " ", disease).title()
    return crop, disease


# Structured recommendation knowledge base covering all 38 PlantVillage crop-disease classes.
KNOWLEDGE_BASE: Dict[str, Dict[str, Any]] = {
    "apple_apple_scab": {
        "crop": "Apple",
        "disease": "Apple Scab",
        "pathogen_type": "Fungal (Venturia inaequalis)",
        "is_healthy": False,
        "symptoms": "Olive-green to dark brown or black velvety spots on leaves and fruit; severely affected leaves may curl, yellow, and drop prematurely.",
        "treatment_guidance": [
            "Prune and remove heavily infected shoots and fallen leaves around the orchard floor to reduce spore carryover.",
            "Improve canopy airflow through selective pruning so foliage dries faster after rain or dew.",
            "Monitor nearby trees for secondary lesion spread during cool, wet spring weather.",
        ],
        "preventive_measures": [
            "Plant scab-resistant apple cultivars where locally adapted.",
            "Rake and compost or destroy fallen autumn leaves to break the overwintering fungal cycle.",
            "Avoid overhead irrigation late in the day to limit prolonged leaf wetness.",
        ],
        "pesticide_suggestions": [
            "Protective or systemic fungicides used for apple scab in approved schedules include captan, mancozeb, sulfur, or triazole/strobilurin options.",
            "Verify local registration, resistance-management rotation, and label instructions with a horticulture officer before spraying.",
        ],
    },
    "apple_black_rot": {
        "crop": "Apple",
        "disease": "Black Rot (Frogeye Leaf Spot)",
        "pathogen_type": "Fungal (Botryosphaeria obtusa)",
        "is_healthy": False,
        "symptoms": "Circular purple-bordered leaf spots with tan or brown centers ('frogeye' pattern), bark cankers on branches, and firm dark fruit rot.",
        "treatment_guidance": [
            "Prune out dead wood, mummified fruits, and branch cankers during dry weather and dispose of them away from the orchard.",
            "Sanitize pruning tools between cuts using an approved disinfectant.",
            "Remove severely infected leaves if practical in small plantings to lower inoculum.",
        ],
        "preventive_measures": [
            "Maintain tree vigor with balanced fertilization and proper watering to reduce canker susceptibility.",
            "Clear mummified fruit from trees and ground after harvest.",
            "Control wounding from insects or mechanical equipment that allows fungal entry.",
        ],
        "pesticide_suggestions": [
            "Protectant fungicides such as captan or copper-based formulations and strobilurin classes are commonly referenced in regional apple spray guides.",
            "Confirm approved products, pre-harvest intervals, and dosage strictly from the local product label.",
        ],
    },
    "apple_cedar_apple_rust": {
        "crop": "Apple",
        "disease": "Cedar Apple Rust",
        "pathogen_type": "Fungal (Gymnosporangium juniperi-virginianae)",
        "is_healthy": False,
        "symptoms": "Bright yellow-orange spots on the upper leaf surface that enlarge and develop tiny dark pycnia, often with orange pustules underneath.",
        "treatment_guidance": [
            "Inspect nearby juniper/red cedar trees within a few hundred meters for gelatinous orange galls in spring and prune them if feasible.",
            "Support affected apple trees with adequate irrigation and nutrition to minimize defoliation stress.",
        ],
        "preventive_measures": [
            "Select rust-resistant apple varieties for new plantings.",
            "Avoid planting apples directly adjacent to susceptible ornamental junipers or eastern red cedar.",
            "Apply timely preventive orchard sanitation prior to spring spore release.",
        ],
        "pesticide_suggestions": [
            "Fungicides containing myclobutanil, mancozeb, or sulfur are commonly listed in agricultural extension advisories for rust control.",
            "Consult local agricultural extension guidance for timing around pink-bud to petal-fall stages.",
        ],
    },
    "apple_healthy": {
        "crop": "Apple",
        "disease": "Healthy",
        "pathogen_type": "None",
        "is_healthy": True,
        "symptoms": "No visible disease lesions, chlorosis patches, or fungal sporulation observed on the leaf sample.",
        "treatment_guidance": [
            "No disease treatment is required based on this visual check.",
            "Continue routine orchard scouting across upper and lower leaf surfaces.",
        ],
        "preventive_measures": [
            "Maintain balanced soil nutrients, mulching, and drip/root-zone irrigation.",
            "Prune annually to preserve good sunlight penetration and air circulation.",
            "Practice post-harvest leaf litter cleanup to prevent disease buildup.",
        ],
        "pesticide_suggestions": [
            "No chemical pesticide or fungicide application is recommended for healthy foliage.",
        ],
    },
    "blueberry_healthy": {
        "crop": "Blueberry",
        "disease": "Healthy",
        "pathogen_type": "None",
        "is_healthy": True,
        "symptoms": "Uniform green leaf coloration with no apparent blight, spots, or powdery residue.",
        "treatment_guidance": [
            "No remedial treatment needed; continue standard crop care.",
            "Periodically check soil pH (typically acidic 4.5–5.5 for blueberries) and moisture.",
        ],
        "preventive_measures": [
            "Use clean mulch and well-drained acidic soil to keep roots healthy.",
            "Avoid waterlogging and overhead watering during cool evenings.",
            "Remove dead canes during dormant pruning.",
        ],
        "pesticide_suggestions": [
            "No chemical control needed.",
        ],
    },
    "cherry_including_sour_powdery_mildew": {
        "crop": "Cherry",
        "disease": "Powdery Mildew",
        "pathogen_type": "Fungal (Podosphaera clandestina)",
        "is_healthy": False,
        "symptoms": "White, powdery fungal growth on young leaves and shoots, accompanied by upward leaf curling, puckering, and stunted shoot tips.",
        "treatment_guidance": [
            "Prune heavily mildewed water sprouts and sucker growth to lower humidity inside the canopy.",
            "Collect and remove infected shoot tips when pruning.",
        ],
        "preventive_measures": [
            "Prune trees to encourage airflow and sunlight penetration.",
            "Avoid excessive nitrogen fertilization that promotes dense, susceptible tender shoots.",
            "Irrigate at the root zone rather than wetting foliage.",
        ],
        "pesticide_suggestions": [
            "Wettable sulfur, potassium bicarbonate, horticultural oils, or approved sterol-inhibitor fungicides are commonly used options depending on cultivar sensitivity.",
            "Check sulfur compatibility with cherry varieties and temperature limits on the product label.",
        ],
    },
    "cherry_including_sour_healthy": {
        "crop": "Cherry",
        "disease": "Healthy",
        "pathogen_type": "None",
        "is_healthy": True,
        "symptoms": "Leaves appear clean, intact, and free of powdery mildew or necrotic spotting.",
        "treatment_guidance": [
            "No disease intervention required.",
            "Continue regular scouting of young shoots during warm, humid periods.",
        ],
        "preventive_measures": [
            "Maintain open canopy pruning and moderate nitrogen fertilization.",
            "Keep orchard floor free of weeds and excess moisture.",
        ],
        "pesticide_suggestions": [
            "No pesticide or fungicide application required.",
        ],
    },
    "corn_maize_cercospora_leaf_spot_gray_leaf_spot": {
        "crop": "Corn (Maize)",
        "disease": "Cercospora Leaf Spot (Gray Leaf Spot)",
        "pathogen_type": "Fungal (Cercospora zeae-maydis)",
        "is_healthy": False,
        "symptoms": "Narrow, rectangular tan-to-gray lesions bounded sharply by leaf veins; lesions can coalesce and blight large leaf areas.",
        "treatment_guidance": [
            "Assess disease severity on upper leaves around tasseling/silking to decide whether economic intervention is warranted with an agronomist.",
            "Incorporate or manage infected crop residue after harvest where soil conservation allows.",
        ],
        "preventive_measures": [
            "Plant maize hybrids with rated resistance to Gray Leaf Spot.",
            "Rotate corn with non-host crops such as soybean or pulses for 1–2 seasons.",
            "Avoid continuous corn-on-corn under heavy residue in high-humidity zones.",
        ],
        "pesticide_suggestions": [
            "Foliar fungicides from strobilurin (QoI) or triazole (DMI) classes are referenced in extension programs for severe outbreaks near tasseling.",
            "Confirm threshold guidelines, approved active ingredients, and label directions locally.",
        ],
    },
    "corn_maize_common_rust": {
        "crop": "Corn (Maize)",
        "disease": "Common Rust",
        "pathogen_type": "Fungal (Puccinia sorghi)",
        "is_healthy": False,
        "symptoms": "Small, oval cinnamon-brown powdery pustules scattered on both upper and lower leaf surfaces, darkening as spores mature.",
        "treatment_guidance": [
            "Evaluate leaf area affected; mild infections on field corn often do not require chemical spraying.",
            "Consult a local agricultural extension officer if severe infection develops early on susceptible sweet corn.",
        ],
        "preventive_measures": [
            "Select maize hybrids carrying rust resistance genes.",
            "Plant within recommended seasonal windows to avoid peak windborne spore arrival.",
        ],
        "pesticide_suggestions": [
            "Where economically justified on high-value or sweet corn, triazole or strobilurin fungicides may be advised by local agronomy services.",
            "Always follow registered product labels and local regulations.",
        ],
    },
    "corn_maize_northern_leaf_blight": {
        "crop": "Corn (Maize)",
        "disease": "Northern Leaf Blight",
        "pathogen_type": "Fungal (Exserohilum turcicum)",
        "is_healthy": False,
        "symptoms": "Long, elliptical, cigar-shaped gray-green to tan lesions (often 2.5–15 cm) running parallel to leaf margins.",
        "treatment_guidance": [
            "Scout fields prior to and during tasseling to gauge spread onto ear leaves.",
            "Manage crop debris post-harvest to reduce overwintering fungal survival.",
        ],
        "preventive_measures": [
            "Use resistant maize hybrids suited to your region.",
            "Practice crop rotation with non-cereal crops.",
            "Maintain balanced potassium and nitrogen fertility.",
        ],
        "pesticide_suggestions": [
            "Registered foliar fungicides (e.g., azoxystrobin, propiconazole, or combination products) are sometimes used when upper-canopy risk is high.",
            "Verify economic thresholds and approved labels with local agricultural specialists.",
        ],
    },
    "corn_maize_healthy": {
        "crop": "Corn (Maize)",
        "disease": "Healthy",
        "pathogen_type": "None",
        "is_healthy": True,
        "symptoms": "Vibrant green leaf tissue with no rust pustules or necrotic blight lesions.",
        "treatment_guidance": [
            "No treatment necessary; continue routine field monitoring.",
        ],
        "preventive_measures": [
            "Maintain recommended plant spacing, weed management, and balanced nutrition.",
            "Rotate crops seasonally to prevent soil and residue-borne pathogens.",
        ],
        "pesticide_suggestions": [
            "No pesticide application needed.",
        ],
    },
    "grape_black_rot": {
        "crop": "Grape",
        "disease": "Black Rot",
        "pathogen_type": "Fungal (Guignardia bidwellii)",
        "is_healthy": False,
        "symptoms": "Reddish-brown circular leaf spots with dark margins and tiny black fungal fruiting bodies (pycnidia) inside the lesion; berries shrivel into hard black mummies.",
        "treatment_guidance": [
            "Remove and destroy mummified grape clusters and heavily infected leaves or tendrils.",
            "Open up the vine canopy through shoot positioning and leaf removal near fruit zones.",
        ],
        "preventive_measures": [
            "Prune thoroughly during dormancy and clear all mummified fruit from trellises and soil.",
            "Maintain good airflow and weed control under vines to speed drying.",
        ],
        "pesticide_suggestions": [
            "Protective and systemic vineyard fungicides such as mancozeb, captan, myclobutanil, or strobilurins are commonly listed in viticulture schedules.",
            "Confirm grape variety safety, harvest intervals, and approved local products.",
        ],
    },
    "grape_esca_black_measles": {
        "crop": "Grape",
        "disease": "Esca (Black Measles)",
        "pathogen_type": "Fungal trunk-disease complex (Phaeomoniella / Phaeoacremonium)",
        "is_healthy": False,
        "symptoms": "Interveinal yellowing or reddish-brown 'tiger-stripe' scorching between green leaf veins, sometimes with dark spotting on berries.",
        "treatment_guidance": [
            "Mark affected vines and consult a viticulture specialist; trunk diseases cannot be cured by foliar sprays alone.",
            "Remove dead or severely declining cordons/trunks cleanly down to healthy wood and destroy infected wood.",
        ],
        "preventive_measures": [
            "Prune during dry weather and protect large pruning wounds with approved wound sealants or biological protectants.",
            "Disinfect pruning tools between vines and avoid stressing vines with poor drainage or overcropping.",
        ],
        "pesticide_suggestions": [
            "Standard foliar fungicides do not cure established trunk infections; wound-protection pastes or biocontrol (e.g., Trichoderma-based) are typically recommended preventively.",
            "Seek diagnosis from a qualified plant pathology lab before trunk removal.",
        ],
    },
    "grape_leaf_blight_isariopsis_leaf_spot": {
        "crop": "Grape",
        "disease": "Leaf Blight (Isariopsis Leaf Spot)",
        "pathogen_type": "Fungal (Pseudocercospora vitis)",
        "is_healthy": False,
        "symptoms": "Irregular dark brown to dull red spots with yellowish halos on mature leaves, causing premature yellowing and defoliation.",
        "treatment_guidance": [
            "Collect fallen diseased leaves and prune excess vegetative growth to reduce humidity.",
            "Ensure vines have balanced nutrition to support recovery.",
        ],
        "preventive_measures": [
            "Follow good canopy trellising and airflow management.",
            "Clear vineyard floor debris after leaf fall.",
        ],
        "pesticide_suggestions": [
            "Copper-based fungicides or broad-spectrum protectants (such as mancozeb) are referenced in extension guides when disease pressure is high.",
            "Always follow registered label instructions and local agricultural advice.",
        ],
    },
    "grape_healthy": {
        "crop": "Grape",
        "disease": "Healthy",
        "pathogen_type": "None",
        "is_healthy": True,
        "symptoms": "Clean, evenly colored grape leaf with no necrotic lesions or interveinal scorching.",
        "treatment_guidance": [
            "No treatment required; continue regular vineyard scouting.",
        ],
        "preventive_measures": [
            "Maintain proper trellising, drip irrigation, and pruning hygiene.",
        ],
        "pesticide_suggestions": [
            "No chemical intervention required.",
        ],
    },
    "orange_haunglongbing_citrus_greening": {
        "crop": "Orange (Citrus)",
        "disease": "Huanglongbing (Citrus Greening)",
        "pathogen_type": "Bacterial (Candidatus Liberibacter spp., vectored by citrus psyllid)",
        "is_healthy": False,
        "symptoms": "Asymmetrical blotchy yellowing (mottling) across leaf veins, thickened leathery leaves, twig dieback, and small, lopsided bitter fruit.",
        "treatment_guidance": [
            "Immediately report suspected Huanglongbing to local agricultural authorities or plant health laboratories for confirmatory PCR testing.",
            "Do not attempt to cure with standard fungicides; if confirmed, affected trees often require regulated removal to protect neighboring groves.",
        ],
        "preventive_measures": [
            "Source only certified disease-free nursery stock.",
            "Monitor and control Asian citrus psyllid insect vectors consistently across the grove.",
            "Inspect neighboring citrus trees and remove neglected host reservoirs where permitted.",
        ],
        "pesticide_suggestions": [
            "Antibacterial foliar sprays do not reliably cure HLB; integrated management focuses on approved vector control (insecticides or horticultural oils targeting psyllids).",
            "Follow regional quarantine and agricultural department regulations strictly.",
        ],
    },
    "peach_bacterial_spot": {
        "crop": "Peach",
        "disease": "Bacterial Spot",
        "pathogen_type": "Bacterial (Xanthomonas arboricola pv. pruni)",
        "is_healthy": False,
        "symptoms": "Small, angular water-soaked spots on leaves that turn purple-brown and may drop out, leaving 'shot-hole' perforations and premature leaf drop.",
        "treatment_guidance": [
            "Avoid working in the orchard when foliage is wet to prevent spreading bacteria from tree to tree.",
            "Prune dead twigs and improve orchard air circulation.",
        ],
        "preventive_measures": [
            "Plant bacterial-spot-resistant peach cultivars.",
            "Avoid wind-exposed sandy sites where windblown sand wounds foliage, or use windbreaks.",
            "Maintain moderate nitrogen levels—excessive soft growth increases susceptibility.",
        ],
        "pesticide_suggestions": [
            "Copper-based bactericides (used carefully during dormant/early stages to avoid phytotoxicity) or approved orchard bactericides may be advised regionally.",
            "Consult a local horticulture officer regarding copper sensitivity on peach leaves.",
        ],
    },
    "peach_healthy": {
        "crop": "Peach",
        "disease": "Healthy",
        "pathogen_type": "None",
        "is_healthy": True,
        "symptoms": "Smooth, healthy green foliage without shot-hole lesions or yellowing.",
        "treatment_guidance": [
            "No treatment required; continue periodic scouting during warm, rainy periods.",
        ],
        "preventive_measures": [
            "Prune annually for airflow and apply balanced orchard fertilization.",
        ],
        "pesticide_suggestions": [
            "No chemical spray needed.",
        ],
    },
    "pepper_bell_bacterial_spot": {
        "crop": "Bell Pepper",
        "disease": "Bacterial Spot",
        "pathogen_type": "Bacterial (Xanthomonas spp.)",
        "is_healthy": False,
        "symptoms": "Small water-soaked circular spots on leaves that enlarge, turn dark brown to black with yellow halos, and cause severe leaf drop.",
        "treatment_guidance": [
            "Remove severely affected lower leaves or heavily diseased plants early in small plots.",
            "Avoid handling or harvesting plants while foliage is wet.",
            "Switch from overhead watering to drip or furrow irrigation immediately.",
        ],
        "preventive_measures": [
            "Use certified pathogen-free or hot-water-treated seeds and healthy transplants.",
            "Rotate peppers and tomatoes away from solanaceous beds for at least 2–3 years.",
            "Sanitize stakes, trays, and tools between seasons.",
        ],
        "pesticide_suggestions": [
            "Fixed copper bactericides (often combined with mancozeb in approved schedules) are commonly used preventively to slow bacterial spread.",
            "Verify local approval, copper resistance status, and label instructions before application.",
        ],
    },
    "pepper_bell_healthy": {
        "crop": "Bell Pepper",
        "disease": "Healthy",
        "pathogen_type": "None",
        "is_healthy": True,
        "symptoms": "Glossy, intact green bell pepper leaves free of water-soaked or necrotic lesions.",
        "treatment_guidance": [
            "No disease management action required.",
        ],
        "preventive_measures": [
            "Continue drip irrigation, mulching, and routine inspection of lower leaves.",
        ],
        "pesticide_suggestions": [
            "No chemical treatment needed.",
        ],
    },
    "potato_early_blight": {
        "crop": "Potato",
        "disease": "Early Blight",
        "pathogen_type": "Fungal (Alternaria solani)",
        "is_healthy": False,
        "symptoms": "Dark brown circular to angular lesions on older lower leaves featuring distinct concentric 'target-board' rings, often bordered by yellowing.",
        "treatment_guidance": [
            "Remove severely spotted lower leaves and keep plants well-nourished (especially adequate nitrogen and potassium) to slow progression.",
            "Avoid overhead irrigation late in the afternoon so leaves dry before nightfall.",
        ],
        "preventive_measures": [
            "Rotate potatoes with non-solanaceous crops (e.g., grains, legumes) for 2–3 years.",
            "Plant certified disease-free seed tubers and destroy volunteer potato plants.",
            "Destroy or deeply bury infected haulms after harvest.",
        ],
        "pesticide_suggestions": [
            "Protectant or systemic fungicides such as mancozeb, chlorothalonil, azoxystrobin, or difenoconazole are commonly referenced in extension guidance.",
            "Rotate fungicide modes of action and follow approved label rates and pre-harvest intervals.",
        ],
    },
    "potato_late_blight": {
        "crop": "Potato",
        "disease": "Late Blight",
        "pathogen_type": "Oomycete (Phytophthora infestans)",
        "is_healthy": False,
        "symptoms": "Rapidly expanding dark water-soaked blotches on leaves and stems with pale green borders and white cottony mold on the underside in humid weather.",
        "treatment_guidance": [
            "Act promptly: remove and destroy isolated infected plants/haulms (bagging before removal) to protect surrounding fields, as Late Blight spreads rapidly.",
            "Consult a local agricultural extension officer immediately during cool, wet conditions.",
        ],
        "preventive_measures": [
            "Use certified blight-free seed tubers and resistant potato cultivars.",
            "Eliminate cull piles and volunteer potatoes near fields.",
            "Avoid excessive irrigation and ensure good field drainage and hill coverage over tubers.",
        ],
        "pesticide_suggestions": [
            "Oomycete-targeted fungicides (such as mancozeb, copper oxychloride, metalaxyl-M combinations, or cymoxanil-based products) are used in regional blight programs.",
            "Strict adherence to local advisories and product labels is essential due to rapid pathogen resistance.",
        ],
    },
    "potato_healthy": {
        "crop": "Potato",
        "disease": "Healthy",
        "pathogen_type": "None",
        "is_healthy": True,
        "symptoms": "Healthy compound green potato leaves with no concentric rings or water-soaked blight.",
        "treatment_guidance": [
            "No treatment required; continue regular field scouting especially during cool, damp weather.",
        ],
        "preventive_measures": [
            "Maintain proper hilling, crop rotation, and certified seed sourcing.",
        ],
        "pesticide_suggestions": [
            "No pesticide application needed.",
        ],
    },
    "raspberry_healthy": {
        "crop": "Raspberry",
        "disease": "Healthy",
        "pathogen_type": "None",
        "is_healthy": True,
        "symptoms": "Clean serrated raspberry leaves showing normal coloration and no viral mottling or rust.",
        "treatment_guidance": [
            "No treatment needed; maintain routine cane inspection.",
        ],
        "preventive_measures": [
            "Remove spent fruiting canes after harvest, keep rows narrow for airflow, and use drip irrigation.",
        ],
        "pesticide_suggestions": [
            "No chemical spray required.",
        ],
    },
    "soybean_healthy": {
        "crop": "Soybean",
        "disease": "Healthy",
        "pathogen_type": "None",
        "is_healthy": True,
        "symptoms": "Uniform green trifoliate leaves with no pustules, blight, or mosaic symptoms.",
        "treatment_guidance": [
            "No treatment required; continue standard crop monitoring.",
        ],
        "preventive_measures": [
            "Rotate soybean with cereals, manage weeds, and ensure proper soil drainage.",
        ],
        "pesticide_suggestions": [
            "No pesticide application needed.",
        ],
    },
    "squash_powdery_mildew": {
        "crop": "Squash",
        "disease": "Powdery Mildew",
        "pathogen_type": "Fungal (Podosphaera xanthii / Erysiphe cichoracearum)",
        "is_healthy": False,
        "symptoms": "Talcum-like white powdery spots appearing first on older shaded leaves and stems, eventually yellowing and drying out foliage.",
        "treatment_guidance": [
            "Prune heavily shaded, oldest infected leaves at the base to improve airflow.",
            "Remove post-harvest crop residues promptly so spores do not persist nearby.",
        ],
        "preventive_measures": [
            "Plant powdery-mildew-tolerant squash varieties.",
            "Provide generous plant spacing and morning sunlight exposure.",
            "Avoid crowding vines and excessive nitrogen fertilizer.",
        ],
        "pesticide_suggestions": [
            "Sulfur, potassium bicarbonate, neem/horticultural oils, or targeted fungicides (e.g., myclobutanil) are commonly noted in cucurbit guides.",
            "Avoid spraying sulfur or oils during extreme midday heat to prevent leaf burn; follow label rules.",
        ],
    },
    "strawberry_leaf_scorch": {
        "crop": "Strawberry",
        "disease": "Leaf Scorch",
        "pathogen_type": "Fungal (Diplocarpon earlianum)",
        "is_healthy": False,
        "symptoms": "Numerous small dark purple to reddish-brown irregular blotches on upper leaves that merge, turning entire leaves dry, curled, and 'scorched'.",
        "treatment_guidance": [
            "Remove severely scorched older leaves and renovate strawberry beds after harvest.",
            "Irrigate at soil level using drip lines rather than overhead sprinklers.",
        ],
        "preventive_measures": [
            "Plant disease-free certified runners and scorch-resistant cultivars.",
            "Space plants well, control weeds, and mulch with clean straw to reduce splash.",
        ],
        "pesticide_suggestions": [
            "Captan, copper-based protectants, or approved strawberry foliar fungicides are referenced in extension bulletins if severe infection persists.",
            "Verify pre-harvest intervals and local product registration.",
        ],
    },
    "strawberry_healthy": {
        "crop": "Strawberry",
        "disease": "Healthy",
        "pathogen_type": "None",
        "is_healthy": True,
        "symptoms": "Healthy green trifoliate leaves without purple spotting or marginal scorching.",
        "treatment_guidance": [
            "No treatment needed.",
        ],
        "preventive_measures": [
            "Use clean straw mulch, drip irrigation, and good runner spacing.",
        ],
        "pesticide_suggestions": [
            "No chemical spray required.",
        ],
    },
    "tomato_bacterial_spot": {
        "crop": "Tomato",
        "disease": "Bacterial Spot",
        "pathogen_type": "Bacterial (Xanthomonas spp.)",
        "is_healthy": False,
        "symptoms": "Small, dark, water-soaked greasy spots on leaves (often with yellow halos) that turn dark brown/black and may cause leaf yellowing and drop.",
        "treatment_guidance": [
            "Remove heavily spotted lower leaves and avoid pruning or tying plants when foliage is wet.",
            "Switch to drip irrigation and mulch soil to stop rain/water splash.",
        ],
        "preventive_measures": [
            "Use certified disease-free seed/transplants and sanitize seedling trays.",
            "Rotate out of tomatoes and peppers for 2–3 years.",
            "Stake plants for better airflow.",
        ],
        "pesticide_suggestions": [
            "Copper-based bactericides (sometimes paired with mancozeb where permitted) are commonly used to slow field spread.",
            "Check local agricultural advice and product label limits to avoid copper buildup or phytotoxicity.",
        ],
    },
    "tomato_early_blight": {
        "crop": "Tomato",
        "disease": "Early Blight",
        "pathogen_type": "Fungal (Alternaria linariae / A. solani)",
        "is_healthy": False,
        "symptoms": "Brown-to-black circular spots with characteristic concentric rings on older lower leaves, surrounded by yellowing tissue.",
        "treatment_guidance": [
            "Prune off infected lower leaves cleanly and dispose of them away from the field.",
            "Mulch around plant bases and stake plants to prevent soil splash onto foliage.",
        ],
        "preventive_measures": [
            "Rotate crops away from tomato, potato, and eggplant.",
            "Water at the base in the morning rather than overhead in the evening.",
            "Ensure balanced potassium and nitrogen nutrition.",
        ],
        "pesticide_suggestions": [
            "Protectant fungicides (mancozeb, chlorothalonil, copper) or targeted systemic classes (azoxystrobin, difenoconazole) are commonly cited in tomato management guides.",
            "Follow registered labels, mode-of-action rotation, and waiting periods before harvest.",
        ],
    },
    "tomato_late_blight": {
        "crop": "Tomato",
        "disease": "Late Blight",
        "pathogen_type": "Oomycete (Phytophthora infestans)",
        "is_healthy": False,
        "symptoms": "Large, irregular greenish-black water-soaked patches on leaves and stems; white downy growth may appear on leaf undersides in humid weather.",
        "treatment_guidance": [
            "Remove and bag/destroy severely infected plants immediately to prevent rapid spread across the crop.",
            "Alert nearby growers and consult a local agricultural officer promptly.",
        ],
        "preventive_measures": [
            "Plant late-blight-tolerant tomato varieties and inspect transplants carefully.",
            "Maximize spacing and airflow; avoid wetting leaves.",
            "Destroy volunteer potato/tomato plants nearby.",
        ],
        "pesticide_suggestions": [
            "Targeted anti-oomycete fungicides (e.g., copper protectants, mancozeb, or systemic combinations approved locally) are used in urgent preventive programs.",
            "Strictly verify local approvals and pre-harvest intervals on the product label.",
        ],
    },
    "tomato_leaf_mold": {
        "crop": "Tomato",
        "disease": "Leaf Mold",
        "pathogen_type": "Fungal (Passalora fulva / Fulvia fulva)",
        "is_healthy": False,
        "symptoms": "Pale yellow-green spots on the upper leaf surface paired with velvety olive-green to grayish-purple mold patches on the underside.",
        "treatment_guidance": [
            "Reduce relative humidity (especially in greenhouses/polyhouses) through ventilation, spacing, and pruning lower leaves.",
            "Remove heavily affected leaves carefully to minimize spore dispersal.",
        ],
        "preventive_measures": [
            "Grow leaf-mold-resistant tomato hybrids.",
            "Water early in the day at soil level and keep greenhouse humidity below 85%.",
            "Sanitize greenhouse structures between crops.",
        ],
        "pesticide_suggestions": [
            "Approved protectant fungicides (such as copper or chlorothalonil/strobilurin options depending on protected-crop label) may be advised by local experts.",
            "Verify greenhouse/polyhouse label clearance before any spray.",
        ],
    },
    "tomato_septoria_leaf_spot": {
        "crop": "Tomato",
        "disease": "Septoria Leaf Spot",
        "pathogen_type": "Fungal (Septoria lycopersici)",
        "is_healthy": False,
        "symptoms": "Numerous small circular spots (2–3 mm) with dark brown borders and light tan/gray centers containing tiny black specks, starting on lower leaves.",
        "treatment_guidance": [
            "Prune and discard infected lower leaves promptly and wash hands/tools afterward.",
            "Apply organic mulch beneath plants to block soil-borne spore splash.",
        ],
        "preventive_measures": [
            "Rotate out of solanaceous crops and remove nightshade weeds (e.g., horsenettle).",
            "Stake plants and water strictly at the root zone.",
            "Remove all tomato debris at season end.",
        ],
        "pesticide_suggestions": [
            "Chlorothalonil, mancozeb, or copper-based protectant fungicides are commonly referenced in tomato disease schedules.",
            "Confirm local registration and harvest intervals on the product label.",
        ],
    },
    "tomato_spider_mites_two_spotted_spider_mite": {
        "crop": "Tomato",
        "disease": "Two-Spotted Spider Mite Infestation",
        "pathogen_type": "Arachnid Pest (Tetranychus urticae)",
        "is_healthy": False,
        "symptoms": "Fine yellow/white stippling (pinpoint dots) on upper leaf surfaces, bronzing or curling leaves, and delicate webbing underneath during hot, dry weather.",
        "treatment_guidance": [
            "Inspect leaf undersides with a hand lens to confirm tiny moving mites and webbing.",
            "Wash undersides with a firm water stream on small plots and remove heavily infested leaves.",
            "Avoid unnecessary broad-spectrum insecticides that kill natural predatory mites.",
        ],
        "preventive_measures": [
            "Keep plants adequately irrigated—water-stressed plants attract heavier mite outbreaks.",
            "Control dusty field edges and weeds that harbor mites.",
            "Encourage biological predators such as Phytoseiulus persimilis where available.",
        ],
        "pesticide_suggestions": [
            "Insecticidal soaps, neem/horticultural oils, wettable sulfur, or targeted miticides/acaricides (e.g., abamectin or spiromesifen) are used when thresholds are exceeded.",
            "Always follow label precautions for temperature and beneficial-insect safety.",
        ],
    },
    "tomato_target_spot": {
        "crop": "Tomato",
        "disease": "Target Spot",
        "pathogen_type": "Fungal (Corynespora cassiicola)",
        "is_healthy": False,
        "symptoms": "Small pinpoint dark lesions that expand into brown concentric target-like spots with light centers, often causing yellowing and early leaf drop.",
        "treatment_guidance": [
            "Prune lower leaves and thin dense canopy to improve airflow and reduce leaf wetness.",
            "Collect and remove infected plant residue after harvest.",
        ],
        "preventive_measures": [
            "Rotate crops and avoid planting near infected cucumber, papaya, or older tomato fields.",
            "Maintain balanced fertilization and drip irrigation.",
        ],
        "pesticide_suggestions": [
            "Broad-spectrum protectants (chlorothalonil, mancozeb) or approved systemic fungicides may be recommended by local extension services.",
            "Verify product approval and label instructions for your region.",
        ],
    },
    "tomato_tomato_yellow_leaf_curl_virus": {
        "crop": "Tomato",
        "disease": "Tomato Yellow Leaf Curl Virus (TYLCV)",
        "pathogen_type": "Viral (Begomovirus, transmitted by whiteflies)",
        "is_healthy": False,
        "symptoms": "Upward curling and cupping of young leaves, pronounced yellowing along leaf margins and between veins, stunted bushy growth, and flower drop.",
        "treatment_guidance": [
            "Note: Fungicides and bactericides do NOT cure viral diseases.",
            "Rogue (uproot and bag/destroy) severely infected young plants early to stop whiteflies from spreading the virus to healthy plants.",
            "Control whitefly vectors promptly using yellow sticky traps and integrated pest management.",
        ],
        "preventive_measures": [
            "Plant TYLCV-resistant or tolerant tomato varieties.",
            "Use fine insect-proof netting in nurseries to raise virus-free seedlings.",
            "Control weeds around field margins and avoid overlapping old and new tomato crops.",
        ],
        "pesticide_suggestions": [
            "No chemical spray cures the virus itself; management focuses on approved vector-control measures against whiteflies (e.g., neem oil, insecticidal soap, or locally approved systemic insecticides).",
            "Consult an agricultural officer to avoid whitefly insecticide resistance.",
        ],
    },
    "tomato_tomato_mosaic_virus": {
        "crop": "Tomato",
        "disease": "Tomato Mosaic Virus (ToMV)",
        "pathogen_type": "Viral (Tobamovirus, mechanically transmitted)",
        "is_healthy": False,
        "symptoms": "Light and dark green mottled 'mosaic' patterns on leaves, fern-like or narrow distorted leaflets, and uneven plant stunting.",
        "treatment_guidance": [
            "Note: Chemical fungicides/bactericides cannot cure plant viruses.",
            "Remove infected plants carefully without brushing against healthy plants, and wash hands/tools thoroughly with soap or milk/trisodium phosphate solution.",
            "Do not smoke or handle tobacco products before touching tomato plants (related tobamoviruses spread easily on hands).",
        ],
        "preventive_measures": [
            "Choose ToMV-resistant tomato varieties and certified virus-free seed.",
            "Sanitize stakes, trellises, and pruning shears between plants and seasons.",
            "Rotate away from solanaceous crops and remove infected crop debris completely.",
        ],
        "pesticide_suggestions": [
            "No chemical pesticide cures Tomato Mosaic Virus; strict sanitation and resistant cultivars are the primary controls.",
        ],
    },
    "tomato_healthy": {
        "crop": "Tomato",
        "disease": "Healthy",
        "pathogen_type": "None",
        "is_healthy": True,
        "symptoms": "Healthy compound tomato leaf with uniform green color and no spots, curling, or mottling.",
        "treatment_guidance": [
            "No disease treatment needed; continue weekly inspection of lower leaves and stems.",
        ],
        "preventive_measures": [
            "Maintain staking, mulching, root-zone watering, and crop rotation.",
        ],
        "pesticide_suggestions": [
            "No chemical application required.",
        ],
    },
}

# Build alias lookup map so minor PlantVillage folder spelling differences still resolve cleanly
_ALIAS_MAP: Dict[str, str] = {key: key for key in KNOWLEDGE_BASE}
_ALIAS_MAP.update({
    "tomato_yellow_leaf_curl_virus": "tomato_tomato_yellow_leaf_curl_virus",
    "tomato_tomato_yellowleaf_curl_virus": "tomato_tomato_yellow_leaf_curl_virus",
    "tomato_mosaic_virus": "tomato_tomato_mosaic_virus",
    "tomato_spider_mites_two_spotted_spider_mite": "tomato_spider_mites_two_spotted_spider_mite",
    "cherry_powdery_mildew": "cherry_including_sour_powdery_mildew",
    "cherry_healthy": "cherry_including_sour_healthy",
    "corn_cercospora_leaf_spot_gray_leaf_spot": "corn_maize_cercospora_leaf_spot_gray_leaf_spot",
    "corn_common_rust": "corn_maize_common_rust",
    "corn_northern_leaf_blight": "corn_maize_northern_leaf_blight",
    "corn_healthy": "corn_maize_healthy",
})


def _derive_urgency_and_organic(
    disease_name: str, pathogen_type: str, is_healthy: bool
) -> tuple[str, str, List[str]]:
    """Derive outbreak urgency level and practical organic/low-cost options cleanly."""
    if is_healthy:
        return (
            "Low (Healthy)",
            "ok",
            [
                "Apply well-decomposed compost or vermicompost to maintain strong plant immunity.",
                "Spray diluted neem oil preventively every 14 days only if sucking pests appear nearby.",
            ],
        )

    low_d = disease_name.lower()
    low_p = pathogen_type.lower()

    if "late blight" in low_d or "huanglongbing" in low_d or "citrus greening" in low_d or "virus" in low_p:
        urgency = "High Emergency — Act Today"
        urgency_level = "high"
    elif "bacterial" in low_p or "black rot" in low_d or "scab" in low_d or "early blight" in low_d:
        urgency = "Moderate — Manage Promptly"
        urgency_level = "moderate"
    else:
        urgency = "Moderate — Monitor & Treat"
        urgency_level = "moderate"

    if "viral" in low_p:
        organic = [
            "Remove infected young plants immediately in a sealed bag so insects cannot spread the virus.",
            "Place yellow sticky traps around the field and spray 3% neem oil / neem seed kernel extract (NSKE) to repel whiteflies or aphids.",
        ]
    elif "arachnid" in low_p or "mite" in low_d:
        organic = [
            "Spray a firm water jet under leaves to dislodge mites and dust.",
            "Apply cold-pressed neem oil or potassium insecticidal soap onto leaf undersides in the evening.",
        ]
    elif "bacterial" in low_p:
        organic = [
            "Avoid working in wet plants and remove heavily spotted lower leaves.",
            "Spray Pseudomonas fluorescens bio-bactericide or neem-based botanical formulations preventively where locally available.",
        ]
    elif "powdery mildew" in low_d:
        organic = [
            "Spray diluted baking soda solution (with a drop of mild liquid soap) or 1:10 raw milk-water spray in mild morning sun.",
            "Use neem oil or wettable sulfur (avoid spraying during hot midday sun).",
        ]
    else:
        organic = [
            "Prune and destroy infected lower leaves away from the field; apply mulch to stop soil splash.",
            "Use Trichoderma viride / Bacillus subtilis bio-fungicides or neem oil early before spots cover >15% of foliage.",
        ]

    return urgency, urgency_level, organic


def get_recommendation(predicted_class: str) -> Dict[str, Any]:
    """
    Retrieve structured agricultural recommendation for a predicted crop-disease class.
    Implements Algorithm 6 with fallback and mandatory safety disclaimers.
    """
    norm = _normalize_key(predicted_class)
    canonical_key = _ALIAS_MAP.get(norm, norm)
    entry = KNOWLEDGE_BASE.get(canonical_key)

    if entry is not None:
        urgency, urgency_level, organic = _derive_urgency_and_organic(
            entry["disease"], entry["pathogen_type"], entry["is_healthy"]
        )
        return {
            "raw_class": predicted_class,
            "crop": entry["crop"],
            "disease": entry["disease"],
            "pathogen_type": entry["pathogen_type"],
            "is_healthy": entry["is_healthy"],
            "urgency": urgency,
            "urgency_level": urgency_level,
            "organic_remedies": organic,
            "symptoms": entry["symptoms"],
            "treatment_guidance": entry["treatment_guidance"],
            "preventive_measures": entry["preventive_measures"],
            "pesticide_suggestions": entry["pesticide_suggestions"],
            "disclaimer_short": DISCLAIMER_SHORT,
            "disclaimer_chemical": DISCLAIMER_CHEMICAL,
            "knowledge_base_matched": True,
        }

    crop, disease = format_class_display(predicted_class)
    is_healthy = "healthy" in norm
    pathogen = "None" if is_healthy else "Requires local expert verification"
    urgency, urgency_level, organic = _derive_urgency_and_organic(disease, pathogen, is_healthy)
    return {
        "raw_class": predicted_class,
        "crop": crop,
        "disease": disease,
        "pathogen_type": pathogen,
        "is_healthy": is_healthy,
        "urgency": urgency,
        "urgency_level": urgency_level,
        "organic_remedies": organic,
        "symptoms": (
            "No disease symptoms expected."
            if is_healthy
            else "Visual anomalies detected matching the predicted crop-disease category. Inspect upper and lower leaf surfaces carefully."
        ),
        "treatment_guidance": [
            "Consult a qualified local agricultural extension officer or plant clinic for field-level confirmation."
            if not is_healthy
            else "No remedial treatment required; continue regular crop monitoring."
        ],
        "preventive_measures": [
            "Practice crop rotation, field sanitation, balanced nutrition, and root-zone irrigation."
        ],
        "pesticide_suggestions": [
            "No pesticide recommendation without confirmed diagnosis."
            if is_healthy
            else "Confirm diagnosis locally before selecting any registered crop-protection product."
        ],
        "disclaimer_short": DISCLAIMER_SHORT,
        "disclaimer_chemical": DISCLAIMER_CHEMICAL,
        "knowledge_base_matched": False,
    }


def list_all_recommendations() -> List[Dict[str, Any]]:
    """Return all curated knowledge-base entries sorted by crop and disease name."""
    entries = []
    for key, val in KNOWLEDGE_BASE.items():
        item = dict(val)
        item["key"] = key
        entries.append(item)
    return sorted(entries, key=lambda x: (x["crop"], x["is_healthy"], x["disease"]))


def get_supported_crops() -> List[str]:
    """Return sorted list of the exact 14 supported crops."""
    return sorted({v["crop"] for v in KNOWLEDGE_BASE.values()})


def get_class_crop_name(raw_label: str) -> str:
    """Resolve the human-readable crop name for any of the 38 PlantVillage class labels."""
    norm = _normalize_key(raw_label)
    canonical_key = _ALIAS_MAP.get(norm, norm)
    entry = KNOWLEDGE_BASE.get(canonical_key)
    if entry:
        return entry["crop"]
    crop, _ = format_class_display(raw_label)
    return crop


def get_live_recommendation(predicted_class: str) -> Dict[str, Any]:
    """
    Retrieve recommendation from SQLite `disease_advisories` table (editable via Admin Portal)
    and fall back to the static KNOWLEDGE_BASE if outside app context or missing.
    """
    norm = _normalize_key(predicted_class)
    canonical_key = _ALIAS_MAP.get(norm, norm)
    try:
        from src.database import DiseaseAdvisory

        row = DiseaseAdvisory.query.filter_by(class_key=canonical_key).first()
        if row is not None:
            data = row.to_dict()
            urgency, urgency_level, organic = _derive_urgency_and_organic(
                data["disease"], data["pathogen_type"], data["is_healthy"]
            )
            return {
                "raw_class": predicted_class,
                "crop": data["crop"],
                "disease": data["disease"],
                "pathogen_type": data["pathogen_type"],
                "is_healthy": data["is_healthy"],
                "urgency": urgency,
                "urgency_level": urgency_level,
                "organic_remedies": organic,
                "symptoms": data["symptoms"],
                "treatment_guidance": data["treatment_guidance"],
                "preventive_measures": data["preventive_measures"],
                "pesticide_suggestions": data["pesticide_suggestions"],
                "disclaimer_short": DISCLAIMER_SHORT,
                "disclaimer_chemical": DISCLAIMER_CHEMICAL,
                "knowledge_base_matched": True,
            }
    except Exception:
        pass
    return get_recommendation(predicted_class)


def list_live_recommendations() -> List[Dict[str, Any]]:
    """List all 38 advisories from SQLite if available, else from static KNOWLEDGE_BASE."""
    try:
        from src.database import DiseaseAdvisory

        rows = DiseaseAdvisory.query.all()
        if rows:
            items = [r.to_dict() for r in rows]
            return sorted(items, key=lambda x: (x["crop"], x["is_healthy"], x["disease"]))
    except Exception:
        pass
    return list_all_recommendations()
