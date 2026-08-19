# -*- coding: utf-8 -*-
"""The 26 villagers: who they are, where they live, where they work, and what
they say.

One entry per sprite on villagers_sheet.png, in sheet order. `home` and `work`
are building ids and work-anchor names resolved against data/scene.json at spawn
time, so nothing here hardcodes a coordinate - if the layout moves a building,
its residents move with it.

`lines` is what they say when you talk to them. Written in character for the
trade and the age, no placeholder text.
"""

# work anchors, resolved to tiles in game/villagers.py from scene data
STALL = "stall"
FORGE = "forge"
FIELD = "field"
CHAPEL = "chapel"
INN = "inn"
MILL = "mill"
ORCHARD = "orchard"
WELL = "well"
SQUARE = "square"
DOCK = "pond"
BARN = "barn"
BAKERY = "bakery"

ADULT, ELDER, CHILD = "adult", "elder", "child"

ROSTER = [
    {
        "sprite": "farmer", "name": "Tobias Renn", "age": ADULT,
        "home": "cottage_s_2", "work": FIELD,
        "lines": ["Third year running the east strip has come in short. "
                  "Soil's tired, and so am I.",
                  "Don't walk on the carrots."],
    },
    {
        "sprite": "basket_woman", "name": "Maren Ashby", "age": ADULT,
        "home": "cottage_nw_1", "work": STALL,
        "lines": ["Apples, if you want them. Bruised ones are cheaper and "
                  "taste the same in a pie."],
    },
    {
        "sprite": "smith", "name": "Dunkan Ore", "age": ADULT,
        "home": "cottage_s_1", "work": FORGE,
        "lines": ["Mind the sparks. They go further than you'd think.",
                  "I can put an edge on anything except an argument."],
    },
    {
        "sprite": "baker", "name": "Pell Crumb", "age": ADULT,
        "home": "cottage_ne_2", "work": BAKERY,
        "lines": ["Second batch is out at noon. The first batch is for people "
                  "who get up."],
    },
    {
        "sprite": "innkeeper", "name": "Hollis Vane", "age": ADULT,
        "home": "inn", "work": INN,
        "lines": ["Room's yours if you've coin and no strong opinions.",
                  "The wizard's tab is longer than the road out of here."],
    },
    {
        "sprite": "angler", "name": "Fen Marrow", "age": ADULT,
        "home": "cottage_nw_2", "work": DOCK,
        "lines": ["Pond's got three big carp in it. Had four.",
                  "I don't fish the far side. Not since they cut those stones "
                  "out to the rock.",
                  "Fish don't care that you're in a hurry."],
    },
    {
        "sprite": "elder_man", "name": "Old Bram", "age": ELDER,
        "home": "hobbit_hole_1", "work": STALL,
        "lines": ["I've sat on this bench through two floods and one very bad "
                  "wedding.",
                  "That face out on the pond rock? Leave it be. It's got "
                  "opinions, and it's had nine hundred years to sharpen them."],
    },
    {
        "sprite": "elder_woman", "name": "Goodwife Perrin", "age": ELDER,
        "home": "cottage_nw_1", "work": CHAPEL,
        "lines": ["Somebody has to sweep the chapel, and somebody is always me.",
                  "You've got your mother's chin. Whoever she was."],
    },
    {
        "sprite": "monk", "name": "Brother Anselm", "age": ADULT,
        "home": "chapel", "work": CHAPEL,
        "lines": ["The bell wants re-hanging. I've been saying so for six years.",
                  "Peace and quiet, in that order. You can't have the first "
                  "without the second."],
    },
    {
        "sprite": "guard", "name": "Serjeant Halbrook", "age": ADULT,
        "home": "inn", "work": SQUARE,
        "lines": ["Nothing to report. Nothing ever to report.",
                  "Keep to the roads after dark and we'll both have an easy night."],
    },
    {
        "sprite": "elf_woman", "name": "Lisbeth of the Reeds", "age": ADULT,
        "home": "cottage_ne_1", "work": FIELD,
        "lines": ["Your village measures time in harvests. I find it charming.",
                  "The oaks on the west edge are older than your chapel. Be "
                  "civil to them."],
    },
    {
        "sprite": "elf_archer", "name": "Ilwen Fairshot", "age": ADULT,
        "home": "cottage_ne_1", "work": SQUARE,
        "lines": ["I walk the treeline twice a day. Habit, mostly.",
                  "There's a face on the rock in the middle of the pond, and "
                  "some days it's watching the water. Some days it isn't."],
    },
    {
        "sprite": "halfling_man", "name": "Bodo Tunnelly", "age": ADULT,
        "home": "hobbit_hole_2", "work": STALL,
        "lines": ["Second breakfast is a legal requirement in my house.",
                  "Mind your head coming in. Everyone says that. Nobody listens."],
    },
    {
        "sprite": "halfling_baker", "name": "Rosie Tunnelly", "age": ADULT,
        "home": "hobbit_hole_2", "work": BAKERY,
        "lines": ["Pie's hot. Pie's always hot. That's the whole trick.",
                  "Don't tell Pell, but I use more butter than he does."],
    },
    {
        "sprite": "shepherd", "name": "Crane Whitlock", "age": ADULT,
        "home": "hobbit_hole_3", "work": FIELD,
        "lines": ["Six ewes, two lambs, and one of them is an idiot.",
                  "Gate's been off its hinge since spring. It's on the list."],
    },
    {
        "sprite": "grey_elder", "name": "Mother Ives", "age": ELDER,
        "home": "cottage_nw_2", "work": CHAPEL,
        "lines": ["I remember when the square was mud and we liked it less.",
                  "Ask me again in the morning. I'm better in the morning."],
    },
    {
        "sprite": "woodcutter", "name": "Garrik Holt", "age": ADULT,
        "home": "cottage_s_1", "work": FORGE,
        "lines": ["I cut on the east side only. West side, you take one tree "
                  "and something takes note.",
                  "Woodpile's behind the forge if you're cold."],
    },
    {
        "sprite": "herbalist", "name": "Sable Wren", "age": ADULT,
        "home": "cottage_nw_1", "work": STALL,
        "lines": ["Feverfew, comfrey, and a thing I won't name in the street.",
                  "You look like you've been sleeping badly. I've got something "
                  "for that."],
    },
    {
        "sprite": "scribe_woman", "name": "Della Quill", "age": ADULT,
        "home": "cottage_ne_2", "work": SQUARE,
        "lines": ["I keep the tally, the rolls and everyone's business.",
                  "The notice board is not a suggestion box. I've had to say "
                  "that out loud."],
    },
    {
        "sprite": "water_carrier", "name": "Piet Kell", "age": ADULT,
        "home": "cottage_s_2", "work": WELL,
        "lines": ["Eleven trips a day. I've counted, which was a mistake.",
                  "The well's cold all the way down. Nobody knows how far."],
    },
    {
        "sprite": "child_runner", "name": "Tam", "age": CHILD,
        "home": "cottage_s_2", "work": WELL,
        "lines": ["I'm not allowed past the bridge! But I've BEEN past the "
                  "bridge.",
                  "Bet you can't catch me. Grown-ups never can."],
    },
    {
        "sprite": "child_hoop", "name": "Nell", "age": CHILD,
        "home": "cottage_nw_1", "work": WELL,
        "lines": ["Watch! Watch watch watch — did you see it go round?",
                  "Nine times without dropping it. Nine!"],
    },
    {
        "sprite": "child_sword", "name": "Bram the Younger", "age": CHILD,
        "home": "hobbit_hole_1", "work": SQUARE,
        "lines": ["I'm guarding the well. From bandits. And also from Nell.",
                  "Grandad says I hold it wrong. Grandad is very old."],
    },
    {
        "sprite": "child_cat", "name": "Wren", "age": CHILD,
        "home": "cottage_ne_2", "work": ORCHARD,
        "lines": ["This is Biscuit. She's mine now. She doesn't know that yet.",
                  "She sleeps in the bakery where it's warm. Don't tell Pell."],
    },
    {
        "sprite": "child_toddler", "name": "Pip", "age": CHILD,
        "home": "inn", "work": WELL,
        "lines": ["Duck!", "Big duck."],
    },
    {
        "sprite": "child_net", "name": "Corin", "age": CHILD,
        "home": "cottage_nw_2", "work": DOCK,
        "lines": ["I catch the little ones and put them back. That's the game.",
                  "Fen says I'll be better than him. Fen says a lot of things."],
    },
]
