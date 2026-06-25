The fruit fly's recognition of spatial orientation and position relies primarily on a brain region at the center of its brain known as the Central Complex (CX). The neural circuit of this region acts like a high-precision biological compass and odometer, accurately navigating both within visual range and in the dark by fusing internal motion cues with external visual cues in real time [FlyGM](https://github.com/sjcabs/fly_connectome_data_tutorial).
Using FlyWire's complete connectome data, scientists have now thoroughly mapped the hard-wired structure of this spatial-recognition circuit. Its core operating mechanism is divided into the following three key steps:
## 1. Angle and Orientation Recognition: the Ring-Shaped "Biological Compass"
The fruit fly brain's ellipsoid body (EB) is a naturally ring-shaped neural structure.

* Compass needle (E-PG neurons): Within the EB region, the E-PG (Ellipsoid-Protocerebral-Gall) neurons act as the compass "needle." These neurons are arranged in a ring, and their electrical activity converges into a localized strong signal (called an activity "bump").
* Orientation mapping: When the fly faces a particular direction in space, this electrical-activity "bump" settles at the corresponding angular position in the ring. As the fly turns, the bump rotates synchronously within the ring, representing in real time the fly's absolute heading in space.

## 2. Visual-Cue Anchoring: "Calibrating" the Outdoor Compass
In a lit environment, the fly calibrates its orientation using visual landmarks.

* From vision to navigation (ER neurons): Environmental landmark information captured by the fly's retina is relayed via the anterior visual pathway to the ER (Ring neurons).
* Synaptic-plasticity adjustment: ER neurons connect extensively to the E-PG compass neurons. Through a synaptic-plasticity mechanism known as "Hebbian learning," the fly quickly learns to bind "a bright spot on the left" or "a dark line on the right" to a specific compass angle. Even when the visual scene shifts, the compass can be calibrated precisely.

## 3. Self-Motion Estimation: "Dead-Reckoning" Navigation in the Dark
When the fly is in complete darkness, having lost visual landmarks, it can still recognize space and walk in a straight line. This relies on self-motion estimation (Path Integration):

* Turn-rate input (P-EN neurons): When the fly walks and turns its head left or right, its optic flow and vestibular sense (via mechanoreceptors) activate the P-EN neurons.
* Estimating bump movement: P-EN neurons connect asymmetrically to the two sides of the E-PG compass. When the fly turns left, P-EN pushes the electrical-activity "bump" within the EB ring to the left; turning right pushes it to the right. In this way, even with its eyes closed, the fly's brain can update its current heading and relative position in space in real time by computing its own stride and turn rate.

------------------------------
## Python Exploration Tip
If you have already configured fafbseg, you can use the following code to directly download and locally extract the data for the core compass neurons (E-PG) of this spatial-recognition system:

```python
from fafbseg import flywire
# Set to use the latest public dataset snapshot
flywire.set_default_dataset("public")
# Retrieve the corresponding FlyWire Root IDs by cell-type name (E-PG neurons)
# (Note: this illustrates the logic of retrieving cell types via the annotation library)
epg_neurons = flywire.search_annotations("type: E-PG")
print(f"Found {len(epg_neurons)} compass neurons in total")
# Extract the connectivity of the first compass neuron to see how it wires to the Ring neurons (ER) responsible for visual input
if len(epg_neurons) > 0:
    sample_id = epg_neurons['root_id'].iloc[0]
    synapses = flywire.get_synapses(sample_id)
    print(synapses.head())
```

The spatial-recognition circuit is one of the most classic models in computational neuroscience.

* Would you like me to bring in a more specific mathematical / neural-network model (such as a continuous attractor neural network, CANN) to explain how that "electrical-activity bump" is stably maintained and moved within the ring?
* Or would you like to know how this spatial-orientation data is specifically applied to reinforcement-learning training of a MuJoCo virtual fruit fly?

Please let me know whether you lean more toward the biological-network computing principles or the robotics/AI applications.
