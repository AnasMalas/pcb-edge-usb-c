# PCB Edge USB C Connector Library
Use your PCB itself as a USB-C connector! This KiCad library contains symbols and footprints for 10, 14, and 24 contact versions. Looking for the EasyEDA version? It has been archived at [pcb-edge-usb-c-easyeda](https://github.com/AnasMalas/pcb-edge-usb-c-easyeda).

<p align="center">  <img src="Media/PCB_Type_C.jpg"/>   </p>

Note: this is a female/port connector, you need to use a USB C cable with it. USB drives and cables have male/plug connectors.

Note: this footprint does not work with standard 1.6 mm PCBs. Your PCB must be 0.6 or 0.8 mm thick. I tested both and I recommend 0.8 mm PCB as that gives it very little freedom to wobble. Both have been very reliable. Another point for 0.8 mm is [a white paper from USB IF using 0.8 mm for a similar fully featured test connector](https://www.usb.org/sites/default/files/USB4_Gen3_plug_HS_design_guide_white_paper_2020_10_27.pdf).

This footprint is optimized to get the best of both worlds between following the spec and DFM. For example, the dogbone cutouts allow the right dimension at the tip of the plug, adding some much needed support. The slot width is made with PCB edge routing tolerance in mind, and silkscreen adds a layer of protection against the small ground pins found on the inner tip of plugs.

Add a thin layer of metal on both sides to get the silkscreen area to 1.2 mm thick to better support and strengthen the connector.

## What changed
The footprints were totally overhauled including fixes and improvements to the following:

- The outline now includes points to make PCB outline creation easier, the dogbones were moved slightly, and small fillets were added.
- Pads now have the right settings, and the ground pads reach the edge for easier routing.
- Rule areas were overhauled to work correctly, including an internal keepout where the latch might wear into the PCB.

<p align="center"><img src="Media/PCBTypeC_14P-before-after.png" alt="14-contact footprint before and after v2" /></p>

## Testing and usecases
One of the main use case of such a connector is for ports that will be used a handful of times, such as an MCU debug port. Another use case is when the PCB assembly needs to be impossibly thin while USB is not in use, such as [a USB powered business card](https://anasmalas.com/bcv2), and it might be a valid choice for ultra cheap toys or gadgets like tiny USB PCB flashlights.

<p align="center">
  <img src="https://anasmalas.com/assets/images/posts/bcv2/bcv2-narrow-1400.webp" alt="The Negotiator II business card on a power bank outdoors" width="680" />
  <br />
  <sub>Photo is from <a href="https://anasmalas.com/bcv2/">anasmalas.com/bcv2</a> and is excluded from the project's CC0 license and is linked to but not part of this repo</sub>
</p>

USB C is an extremely reliable connector. With this footprint, we throw that out of the window. Instead of tens of thousands of mating cycles, this connector may sustain tens to hundreds of insertions with ENIG plating before the traces wear through or peel off, depending on the PCB process. While this may be better with hard gold, the internal latch will wear the fiberglass enough that the cable might not stay in place. This is not a reliability focused connector.

Do not use this for a frequently accessed or important connector like the main battery charging port, it is not reliable enough.

Some tests were done to verify the ability of this connector, photos and videos can be found in Media. Here are some highlights. Note: All these tests were done on a 0.6 mm 4 layer PCB from JLCPCB, results may vary, especially with a 0.8 mm.

### Contact wear
One mating cycle
<p align="center">  <img src="Media/single_insertion_wear_contacts.JPG"/>   </p>
<p align="center">  <img src="Media/single_insertion_wear_contacts_3.JPG"/>   </p>

100 mating cycles without power, 5 mating cycles at 6V 5A (resistive load with long leads), and 5 mating cycles at 20V 1.5A
<p align="center">  <img src="Media/110_insertion_wear_contacts_5.JPG"/>   </p>
<p align="center">  <img src="Media/110_insertion_wear_contacts_11.JPG"/>   </p>

### Latch wear
After one mating cycle
<p align="center">  <img src="Media/single_insertion_wear_latch.JPG"/>   </p>

After 110 mating cycles, there is significant wear and the cable holds its place but is easy to unlatch. Note that the latch may be grounded, so by wearing into the side of the board, it might come in contact with inner planes. It would be better to not allow power planes near the latch edges.
<p align="center">  <img src="Media/110_insertion_wear_latch.JPG"/>   </p>

### Bend and break
Side to side and twisting movement is very minimal. Without the metal shell or the additional midplane thickness, there is a lot of "up and down" movement possible.
<p align="center">  <img src="Media/flex_test.jpg"/>   </p>

0.1 Nm is enough to snap this connector on the tested 0.6 mm PCB, after significant deflection. Only some layers of the PCB break and the conenctor can still be inserted and removed (test can be seen in a video in Media)
<p align="center">  <img src="Media/snap_test_torque.JPG"/>   </p>

Due to the top layer being intact, the port is still useable, but may need a cable flip
<p align="center">  <img src="Media/snap_test_contact.jpg"/>   </p>

### Thermal
A 15 minute thermal soak test was ran at 5A after 100 mating cycles, and showed a temperature rise of 30-40 C. The cable used had an integrated LED display and an LDO, and the design used a PMOS that got warm too, so it is hard to isolate the thermal performance of this port.
<p align="center">  <img src="Media/thermal_test_15_min_at_5A.jpg"/>   </p>

A video in the Media folder shows the moment the connector is disconnected without stopping the load. No significant heating is obvious on the individual traces
<p align="center">  <img src="Media/thermal_test_15_min_at_5A_unplug.jpg"/>   </p>


## Install in KiCad

Version 2 requires KiCad **10.0 or newer**. The current library files use KiCad 10 formats.

| Symbol and footprint | Contacts |
| --- | --- |
| `PCBTypeC_10P` | Power only |
| `PCBTypeC_14P` | Power and USB 2.0 data |
| `PCBTypeC_24P` | All USB Type-C contacts |

### Official Plugin and Content Manager

1. Open **Plugin and Content Manager** in the KiCad project manager.
2. Select **KiCad official repository**, open the **Libraries** tab, and search for **PCB Edge USB-C**.
3. Click **Install**, then **Apply Pending Changes**.

### Install from a release ZIP

Download the latest release, which looks like `pcb-edge-usb-c-<version>.zip`. Open KiCad's **Plugin and Content Manager**, choose **Install from File…** and select the ZIP. [GitHub Releases](https://github.com/AnasMalas/pcb-edge-usb-c/releases)

### Note: Upgrade from the old package

Uninstall `pcbtypec` from PCM before installing this one (`com.github.anasmalas.pcb-edge-usb-c`). If an older installation already uses the `PCM_PCB_USBC` nickname, remove that library-table entry or point it at the v2 library.