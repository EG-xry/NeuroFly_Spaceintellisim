Using Python's fafbseg-py library (maintained by [navis-org/fafbseg-py](https://github.com/navis-org/fafbseg-py)) is the most mainstream way to download and analyze fruit-fly whole-brain (FlyWire FAFB) neurons, synapses, and 3D morphology. [1, 2]
The following is a complete hands-on guide to installation, API authentication setup, and data download: [3]
## 1. Environment Setup
Install the stable release of fafbseg and its dependencies via pip:

```bash
pip install fafbseg -U
```

(Note: Windows users are advised to run inside a WSL virtual Linux environment to avoid compilation failures in its low-level dependency libraries.) [4]

## 2. Configure the FlyWire Access Token
FlyWire restricts anonymous high-frequency downloads; you must bind a Google account to obtain a Secret key: [3]

1. Visit the authentication page: DAF-APIs Auth Token, and log in with your FlyWire account (Google account).
2. The page will display a string similar to "ghd2nfk67kdnd..."; copy it.
3. Open a Python terminal and run the following command to save it permanently on your local computer: [3]

```python
from fafbseg import flywire

# Replace with the actual Token string you obtained
flywire.set_chunkedgraph_secret("your-Token-string")
```

## 3. Hands-on Code for API Data Download
After authentication, you can call specific APIs to extract specific neurons, synapses, and 3D models.

### Example A: Set the default dataset and query materialization versions

```python
import pandas as pd
from fafbseg import flywire

# 1. Switch to the public dataset (no barrier)
flywire.set_default_dataset("public")

# 2. View the currently available data snapshot versions (Materialization Versions)
versions = flywire.get_materialization_versions()
print("Available data version list:", versions)
```

### Example B: Batch-extract a neuron's synaptic connectivity (Connectivity)
Given one or more neuron IDs (Root IDs), you can download its complete upstream (Inputs) and downstream (Outputs) synaptic connectivity matrix: [5]

```python
# Assume this is the FlyWire Root ID of a known dopaminergic neuron
neuron_id = 720575940621039744

# Get all synapse counts and details for this neuron
# materialization can take a specific version number (e.g., 783) or 'auto' to match automatically
synapses = flywire.get_synapses(neuron_id, materialization='auto')

# Print the first 5 rows of synapse data, including the synapse's spatial coordinates (x, y, z), the associated partner ID, and the confidence score
print(synapses.head())
```

### Example C: Download a neuron's 3D skeleton model (Skeletons)
If you need to import a neuron's mesh morphology into 3D software (e.g., Blender) or compute neuron morphological features, you can download the 3D skeleton model via the API: [6, 7]

```python
# Download the 3D skeleton model of a specific neuron (will automatically invoke and depend on the navis library)
# The first run will pull the corresponding mesh/skeleton data from cloud storage (CloudVolume)
neuron_skeleton = flywire.get_skeletons(neuron_id)

# View the neuron's basic morphological information (e.g., total length, number of branch points, etc.)
print(neuron_skeleton)

# Quickly plot the neuron's 3D morphology locally (requires matplotlib/plotly installed in the environment)
neuron_skeleton.plot3d()
```

### Example D: Filter data by brain region or cell type (Annotations)
Combined with the [flywire_annotations](https://github.com/flyconnectome/flywire_annotations) label library, you can obtain a list of a specific class of neurons: [8]

```python
# Set the matching annotation version (e.g., release version v2.0.0)
flywire.set_default_annotation_version('v2.0.0')

# Query the list of neuron IDs across the whole brain that are annotated as "neurotransmitter is dopamine" or located in a specific brain region (e.g., the central complex CC)
# Note: the specific API updates in real time according to CAVEclient
```

Did you run into any problems while testing? If you already have a specific fruit-fly neuron ID, or are looking for a list of IDs for a specific functional brain region (e.g., the optic lobe or the antennal lobe), I can help you find the corresponding IDs to plug directly into the code above for download testing.

[1] [https://pypi.org](https://pypi.org/project/fafbseg/)
[2] [https://github.com](https://github.com/navis-org/fafbseg-py)
[3] [https://fafbseg-py.readthedocs.io](https://fafbseg-py.readthedocs.io/en/stable/source/tutorials/flywire_setup.html)
[4] [https://fafbseg-py.readthedocs.io](https://fafbseg-py.readthedocs.io/en/latest/source/install.html)
[5] [https://fafbseg-py.readthedocs.io](https://fafbseg-py.readthedocs.io/en/latest/source/generated/fafbseg.flywire.synapses.get_synapse_counts.html)
[6] [https://fafbseg-py.readthedocs.io](https://fafbseg-py.readthedocs.io/en/latest/source/gallery.html)
[7] https://fafbseg-py.readthedocs.io
[8] [https://fafbseg-py.readthedocs.io](https://fafbseg-py.readthedocs.io/en/latest/source/generated/fafbseg.flywire.set_default_annotation_version.html)
