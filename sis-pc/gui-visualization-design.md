# PC Software · GUI Visualization and Neuron Activation-Path Graphics Design

> **Positioning**: Building on [`software-design-cpu-gpu.md`](software-design-cpu-gpu.md), this adds an **interactive GUI visualization system**, with the focus on **rendering neuron activation paths graphically in real time**-turning "invisible neural computation" into a "visible dynamic map."
>
> This echoes the "dynamic visualization of neural representations" in Figure 6 of the FlyGM paper, upgrading interpretability from a static paper figure to a **real-time interactive tool**.

---

## Part One: Why a GUI + Activation-Path Visualization Is Needed

| Value | Description |
|---|---|
| **Interpretability** | The core advantage of a connectome model is interpretability-the GUI makes "what each neuron is doing" visible in real time |
| **Debugging power** | Bugs like bump drift or abnormal steering become obvious at a glance from the activation map |
| **Biological-alignment verification** | Real-time comparison of bump rotation and functional segregation (visual evidence for L3 dynamic alignment) |
| **Demonstration and teaching** | Intuitively show "how the fruit-fly brain navigates" |
| **Activation-path tracing** | See how information flows from sensory → CX → motor **neuron by neuron** |

> **Core feature: graphical neuron activation paths** - not just showing "which neuron lights up," but showing **the path along which information flows through the connectome** (e.g., visual input → ER → E-PG → PFL3 → DN → motor), dynamically highlighting the activation-propagation chain.

---

## Part Two: Technology Selection

### 2.1 GUI Framework Comparison and Selection

| Option | Pros | Cons | Suitable for |
|---|---|---|---|
| **PyQt/PySide6 + pyqtgraph** | high-performance real-time plotting, mature, native desktop | somewhat heavy | **recommended primary** (strong real-time) |
| Dash/Plotly (Web) | good interactivity, easy to share | weak real-time | remote / reports |
| Matplotlib + FuncAnimation | simple, already in use | poor real-time performance | quick prototype |
| Napari | strong scientific visualization, N-dimensional | learning curve | neural data |
| **Custom OpenGL/ModernGL** | ultimate performance, large-scale nodes | high development effort | tens of thousands of neurons |

> **Recommended combination**: **PySide6 + pyqtgraph** (real-time 2D high performance) + optional **ModernGL** (large-scale 3D connectome rendering). pyqtgraph is designed for real-time scientific data and can smoothly render thousands of nodes with dynamic updates.

### 2.2 Dependencies

```bash
pip install PySide6 pyqtgraph # GUI + real-time plotting
pip install moderngl moderngl-window # optional: large-scale 3D
pip install networkx # graph layout
pip install numpy
```

---

## Part Three: Overall GUI Design

### 3.1 Interface Layout

```mermaid
flowchart TB
    subgraph WIN["SpaceIntelliSim Visualization Main Window"]
        direction TB
        subgraph TOP["Top control bar"]
            CTRL["▶play/⏸pause/⏹stop · speed slider · step"]
        end
        subgraph MID["Main display area (split-screen)"]
            direction LR
            P1["① Connectome activation graph<br/>(neuron nodes + activation paths)"]
            P2["② CX compass panel<br/>(bump ring + heading)"]
            P3["③ Embodied view<br/>(MuJoCo fly + trajectory)"]
        end
        subgraph BOT["Bottom time-series panel"]
            P4["④ Neuron activation time-series heatmap<br/>(Figure 6-style)"]
            P5["⑤ Module status<br/>(steering command / memory / vector)"]
        end
    end
```

### 3.2 Five Visualization Panels

| # | Panel | Content | Corresponding module |
|---|---|---|---|
| ① | **Connectome activation graph** | neuron nodes + dynamic highlighting of activation paths | all |
| ② | CX compass panel | bump ring + current/target heading | M1/M2/M5 |
| ③ | Embodied view | MuJoCo fly + motion trajectory | M10 / environment |
| ④ | Activation time-series heatmap | neuron × time activation intensity (aligned with Figure 6) | all |
| ⑤ | Module status panel | steering / memory / vector values | M6/M7 |

---

## Part Four: Graphical Neuron Activation Paths (Core)

### 4.1 Design Philosophy

> Render the connectome as a **force-directed graph** (aligned with Figure 2b/6a of the paper): neurons = nodes, synapses = edges, with **color/brightness encoding activation intensity** and **animation highlighting the activation-propagation path**.

### 4.2 Three Levels of Visualization

| Level | Content | Implementation |
|---|---|---|
| **Node activation** | each neuron's activation intensity (color/size) | node color mapped to activation intensity |
| **Edge activation (path)** | synapses through which information flows are highlighted | edge brightness ∝ signal strength flowing through |
| **Path tracing (animation)** | how activation propagates from input to output | time animation + flowing-light effect |

### 4.3 Activation-Intensity Computation (aligned with Appendix E of the paper)

```python
# reuse the FlyGM paper's "reduced neural representation intensity"
def compute_activation_intensity(neuron_states):
    """T×N×C state → N activation-intensity scalars"""
    # PCA compress along channels → clip 5-95% → min-max normalize to [0,1]
    intensity = pca_reduce(neuron_states) # aligned with Appendix E
    intensity = np.clip(intensity, p5, p95)
    return minmax_normalize(intensity)
```

### 4.4 Activation-Path Rendering

```python
# viz/activation_graph.py (pyqtgraph)
class ActivationGraphView:
    def __init__(self, connectome):
        self.pos = force_directed_layout(connectome) # force-directed layout (aligned with Fig2b)
        self.nodes = ... # colored by superclass (sensory blue / central green / motor orange)
        self.edges = ...

    def update(self, activation, edge_flow):
        # nodes: activation intensity → color brightness
        self.nodes.setData(
            pos=self.pos,
            brush=intensity_to_color(activation), # brighter = more active
            size=5 + 15*activation) # larger = more active
        # edges: signal-flow strength → highlight (activation path)
        self.edges.setData(
            pen=flow_to_pen(edge_flow)) # edges with flow are highlighted

    def highlight_path(self, src, dst):
        """highlight the activation-propagation path from src to dst (animated flowing light)"""
        path = trace_signal_path(src, dst)
        animate_flow(path) # flowing-light animation
```

### 4.5 Semantic Highlighting of Activation Paths (biological alignment)

Distinguish paths by color according to information-flow type (aligned with flow type):

| Path type | Color | Meaning |
|---|---|---|
| Sensory afferent path | blue | Optic/Sensory → CX |
| Central processing path | green | within CX/MB |
| Motor efferent path | orange | CX → Descending → Motor |
| **Current main activation path** | white/yellow highlight | the trunk of information flow right now |

> **Key interaction**: when the user clicks any neuron, the GUI **traces and highlights the complete activation path of its upstream sources and downstream destinations**-intuitively showing "where this neuron's signal comes from and where it goes," visualizing the information flow of the connectome.

### 4.6 Correspondence with Figure 6 of the Paper

| Paper Figure 6 | GUI real-time version |
|---|---|
| 6a force-directed layout + activation intensity (static, single moment) | Panel ① real-time dynamic version |
| 6c neuron × time heatmap (split by superclass) | Panel ④ real-time scrolling heatmap |
| spectrally ordered neurons | reuse the ordering from Appendix E |

---

## Part Five: Real-Time Data-Flow Architecture

```mermaid
flowchart LR
    ENGINE["SpaceEngine<br/>(11-module simulation)"] -->|each step| BUF["state buffer<br/>(neuron states)"]
    BUF --> INT["activation-intensity computation<br/>(PCA reduce)"]
    INT --> Q["thread-safe queue"]
    Q --> GUI["GUI render thread<br/>(pyqtgraph)"]
    GUI --> P1["① activation graph"]
    GUI --> P2["② bump ring"]
    GUI --> P4["④ time-series heatmap"]
    ENV["MuJoCo"] --> P3["③ embodied view"]
```

> **Thread separation**: the simulation engine runs in a worker thread, the GUI renders in the main thread, decoupled via a **thread-safe queue**-ensuring the GUI does not stutter and the simulation is not slowed by rendering.

```python
# decouple the simulation thread ↔ GUI thread
class SimWorker(QThread):
    data_ready = Signal(dict)
    def run(self):
        for step in simulation:
            state = engine.step(obs)
            self.data_ready.emit({ # send to the GUI thread
                "activation": compute_intensity(state),
                "edge_flow": compute_edge_flow(state),
                "bump": engine.compass.bump,
            })
```

---

## Part Six: Interactive Features

| Feature | Description |
|---|---|
| **Playback control** | play / pause / single-step / speed adjustment |
| **Neuron click** | click a neuron → highlight its activation path (upstream/downstream) |
| **superclass filtering** | check to view only one neuron class (e.g., only CX) |
| **Path-tracing mode** | select an input → output, animate the propagation |
| **Time cursor** | drag the timeline to review any moment |
| **Activation threshold** | slider filters out low-activation neurons (denoising) |
| **Record/export** | export the activation animation as video/GIF |
| **Alignment overlay** | overlay L3 verification phenomena (bump-rotation annotations) |

---

## Part Seven: Integration Position in the Original Software Architecture

Update the directory structure in [`software-design-cpu-gpu.md`](software-design-cpu-gpu.md); `viz/` is extended to:

```
PC/spaceintellisim_sim/
├── ...(existing modules)
└── gui/ # new GUI subsystem
    ├── main_window.py # main window (PySide6)
    ├── sim_worker.py # simulation thread (QThread)
    ├── panels/
    │ ├── activation_graph.py # ① connectome activation graph (core)
    │ ├── compass_panel.py # ② bump ring
    │ ├── embodied_view.py # ③ MuJoCo view
    │ ├── timeline_heatmap.py # ④ activation time-series heatmap (Fig6)
    │ └── module_status.py # ⑤ module status
    ├── render/
    │ ├── graph_layout.py # force-directed layout
    │ ├── activation_intensity.py # PCA activation intensity (Appendix E)
    │ └── path_tracer.py # activation-path tracing
    └── style.py # superclass color scheme (blue/green/orange)
```

### Integration into the Main Loop

```python
# launch the simulation with GUI
from PySide6.QtWidgets import QApplication
from gui.main_window import MainWindow

app = QApplication([])
win = MainWindow(engine=SpaceEngine(...), env=flybody_env)
win.show()
app.exec() # GUI main loop; the simulation runs in the SimWorker thread
```

---

## Part Eight: Performance Considerations

| Challenge | Countermeasure |
|---|---|
| Real-time rendering of thousands of neurons | pyqtgraph GLScatterPlotItem (GPU-accelerated); use ModernGL for very large scale |
| Too many edges (tens of thousands of synapses) | render only active edges (threshold filtering); LOD tiering |
| Rendering slows the simulation | thread separation + queue; GUI frame-drops do not affect the simulation |
| Activation-intensity computation overhead | PCA can be downsampled; compute on GPU |
| Large-graph layout is time-consuming | precompute the layout once, cache node coordinates |

> **Degradation strategy**: when neurons exceed 10,000, use superclass aggregation (one super-node per class) + drill-down inspection to avoid rendering blowup (aligned with the aggregated graph in Figure 2a).

---

## Part Nine: Development Milestones

| Stage | Content | Deliverable |
|---|---|---|
| **G1 Framework** | PySide6 main window + simulation thread | empty GUI runs |
| **G2 Activation graph** | force-directed layout + node activation coloring | static activation graph |
| **G3 Real-time updates** | queue-driven real-time refresh | dynamic activation |
| **G4 Path tracing** | click a neuron to highlight upstream/downstream paths | activation-path visualization |
| **G5 Multi-panel** | integrate bump ring / heatmap / embodied view | full GUI |
| **G6 Interaction** | filtering / time cursor / recording | refined interaction |
| **G7 Performance optimization** | large-scale rendering / degradation strategy | smooth version |

---

## Part Ten: One-Sentence Summary

Building on the PC software design, this adds an **interactive GUI visualization system using PySide6 + pyqtgraph**, whose core feature is the **real-time graphical rendering of neuron activation paths**: it renders the connectome as a force-directed graph (aligned with Figure 2b/6a of the paper), with neuron nodes colored and brightened by activation intensity (reusing the PCA reduced intensity of Appendix E) and synapse edges highlighted by signal flow, and supports **clicking any neuron to trace and highlight its complete upstream/downstream activation-propagation path** (sensory → central → motor , with the current main path highlighted), turning "invisible neural computation" into a "visible dynamic information-flow map." The GUI contains five panels (activation graph / bump ring / embodied view / time-series heatmap / module status), staying smooth through separation of the simulation and render threads + a thread-safe queue, and supports playback control, superclass filtering, path tracing, a time cursor, record/export, and other interactions. It upgrades the static representation figure of FlyGM paper Figure 6 into a **real-time interactive tool**-serving both as a powerful debugging / alignment-verification means (intuitively observing bump rotation and functional segregation) and as a demonstration platform for intuitively showing "how the fruit-fly brain navigates"; it is integrated into the `gui/` subsystem and does not affect the correctness of the core simulation or the golden reference.
