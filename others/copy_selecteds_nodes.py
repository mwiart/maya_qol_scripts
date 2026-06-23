"""

copy selected nodes 
Author: Mathis WIART
Email: wiartmathis.cg@gmail.com
Version: 2.1
Date: 2026-06-23

Description:
Run the script with selected nodes and it will duplicate and connect selected nodes

"""

import maya.cmds as cmds

def copy_selecteds_nodes():
    selection = cmds.ls(sl=True)
    if not selection:
        cmds.warning("Please select some nodes in the Node Editor.")
        return
    node_map = {}

    for node in selection:
        dup = cmds.duplicate(node, name=node + "_copy")[0]
        node_map[node] = dup

    for orig_node in selection:
        connections = cmds.listConnections(orig_node, connections=True, plugs=True) or []
        for i in range(0, len(connections), 2):
            dest = connections[i]
            src = connections[i + 1]

            if ".output" in src or cmds.connectionInfo(src, isSource=True):
                src_node = src.split('.')[0]
                dest_node = dest.split('.')[0]
            else:
                src_node = dest.split('.')[0]
                dest_node = src.split('.')[0]
                src, dest = dest, src

            if src_node in node_map and dest_node in node_map:
                new_src = src.replace(src_node, node_map[src_node], 1)
                new_dest = dest.replace(dest_node, node_map[dest_node], 1)

                try:
                    cmds.connectAttr(new_src, new_dest, force=True)
                except Exception as e:
                    cmds.warning(f"Could not connect {new_src} → {new_dest}: {e}")

    cmds.select(list(node_map.values()))
    print(f"Duplicated {len(node_map)} nodes")

if __name__ == "__main__":
    copy_selecteds_nodes()

def onMayaDroppedPythonFile(*args):
    copy_selecteds_nodes()
