"""
transfer blendShape

Author: Mathis WIART
Email: wiartmathis.cg@gmail.com
Version: 2.1
Date: 2026-06-23

Description:
Transfer blendShape from one mesh to another even if the topology is different
Meshes must be in the same position and orientation

BUTTONS:
duplicate_blendShape = duplicate the blendShape and the INPUT connection
repalce_blendShape   = duplicate the blendShape and the INPUT AND OUTPUT connection
copy_blendShape      = duplicate the blendShape WITHOUT any connection
copy_connection      = copy the connection of the blendShape to another blendShape node
copy_print           = copy the connection of the blendShape to the clipboard
paste_print          = paste the connection of the blendShape from the clipboard

"""


import maya.cmds as cmds
import json
from PySide6 import QtWidgets, QtCore, QtGui

#-------------------
# BLENDSHAPE TOOLS
#-------------------
def get_blendShapes(mesh:str)->list[str]:
    print(mesh)
    if cmds.objectType(mesh,isType="blendShape"):
        blendshape= mesh
    else:
        deformers = cmds.findDeformers(mesh)
        blendshapes = cmds.ls(deformers,type="blendShape")

    return blendshapes

def get_targets(blendShape):
    targets = cmds.listAttr(blendShape+".w",m=1)

    clean_target = []
    for t in targets:
        if cmds.attributeQuery(t,node=blendShape ,exists=1):
            clean_target.append(t)
        else:
            Warning(f"can't find attribute = {t}")
    return clean_target

def create_new_bs(past_mesh,new_meshs):
    return cmds.blendShape(new_meshs,past_mesh)[0]

def set_bs_value(blendShape_node,target_default_value):
    for target, weight in target_default_value.items():
        cmds.setAttr(f"{blendShape_node}.{target}",weight)

def make_bs_zero(blendShape,targets):
    for target in targets:
        cmds.setAttr(f"{blendShape}.{target}",0)

def querry_bs_value(blendShape,targets):
    wieght= {}
    for target in targets : 
        value = cmds.getAttr(f"{blendShape}.{target}")
        wieght[target] = value
    return wieght

#------------------- 
# CONNECTION TOOLS
#-------------------

def get_connection(node,attributes):
    attribute_connections = {}
    for attribute in attributes:
        input_connection= cmds.listConnections(f"{node}.{attribute}",plugs=1,s=1,d=0,scn=1)
        output_connection= cmds.listConnections(f"{node}.{attribute}",plugs=1,s=0,d=1,scn=1)
        attribute_connections[attribute] = {"input":input_connection,"outputs":output_connection}
        
    return attribute_connections

def connection_manager(node,attribute_connections:dict,mode = "connect",inout="input,ouput"):

    for obj, data in attribute_connections.items():

        inputs = data["input"]
        if inputs and "input" in inout :
            for input in inputs:
                if mode == "connect":
                    cmds.connectAttr(input,f"{node}.{obj}",f=1)
                else:
                    cmds.disconnectAttr(input,f"{node}.{obj}")
                print(f"{input}, {node}.{obj}")

        outputs = data["outputs"]

        if outputs and "ouput" in inout:
            for output in outputs:
                if mode == "connect":
                    cmds.connectAttr(f"{node}.{obj}",output,f=1)
                else:
                    cmds.disconnectAttr(f"{node}.{obj}",output)
                print(f"{node}.{obj},output")

#------------------- 
# TARGET BAKER
#-------------------
def copy_to_clipboard(data):
    clipboard = QtWidgets.QApplication.clipboard()
    clipboard.setText(str(data))

def paste_from_clipboard():
    clipboard = QtWidgets.QApplication.clipboard()
    data = clipboard.text()
    return data

def copy_paster(mode):
    selection = cmds.ls(sl=True)

    if not selection:
        cmds.warning("Nothing selected.")
        return

    bs_nodes = get_blendShapes(selection[0])

    if mode == "copy":
        connections = []

        for bs_node in bs_nodes:
            targets = get_targets(bs_node)
            connections.append(get_connection(bs_node, targets))

        copy_to_clipboard(json.dumps(connections))
        print(f"Copied connections to clipboard.\n {json.dumps(connections, indent=2)}")

    elif mode == "paste":
        try:
            data = paste_from_clipboard()
            connections = json.loads(data)
        except Exception as e:
            cmds.warning(f"Failed to read clipboard data: {e}")
            return

        for bs_node, connection in zip(bs_nodes, connections):
            connection_manager(bs_node, connection)

        print(f"Pasted from clipboard.\n {json.dumps(connections, indent=2)}")

def create_wrap(wrapper, wrapped):

    cmds.select(wrapped, wrapper)
    cmds.CreateWrap()
    cmds.select(cl=True)
    return

def make_new_meshs(base_mesh,mesh, blendShape_node, targets):

    group = cmds.group(em=1, w=1, n="grp_bs_copy")
    cmds.setAttr(group + ".visibility", 0)
    wrapped_mesh = cmds.duplicate(mesh, n="wrap_mesh")[0]
    cmds.parent(wrapped_mesh, group)
    create_wrap(base_mesh, wrapped_mesh)
    new_mesh = []

    for target in targets:

        cmds.setAttr(f"{blendShape_node}.{target}", 1)
        cmds.refresh()
        dup = cmds.duplicate(wrapped_mesh)[0]
        cmds.setAttr(f"{blendShape_node}.{target}", 0)
        cmds.parent(dup, group)
        new_name =cmds.rename(dup,target)
        new_mesh.append(new_name)

    cmds.delete(wrapped_mesh)

    return new_mesh

def copy_bs(mode):
    selection = cmds.ls(sl=1)
    if len(selection) != 2 :
        cmds.error("selection the copy then paste mesh") 

    cmds.undoInfo(ock=1,cn="copy_blendShape_undo")

    try :

        copy_mesh,past_mesh = selection
        bs_nodes= get_blendShapes(copy_mesh)

        for bs_node in bs_nodes:
            targets = get_targets(bs_node)
            connection = get_connection(bs_node,targets)
            target_default_value = querry_bs_value(bs_node,targets)
            connection_manager(bs_node,connection,mode="disconect")
            make_bs_zero(bs_node,targets)

            if mode != "only_connection":

                new_meshs = make_new_meshs(copy_mesh,past_mesh,bs_node,targets)
                bs_node_n = create_new_bs(past_mesh,new_meshs)

            else:
                print("only connection")
                bs_node_n= get_blendShapes(past_mesh)

            set_bs_value(bs_node_n,target_default_value)
            set_bs_value(bs_node,target_default_value)


            if mode == "no_connection":

                connection_manager(bs_node,connection,mode="connect")

            elif mode =="duplicate":

                connection_manager(bs_node_n,connection,mode="connect",inout="input")
                connection_manager(bs_node,connection,mode="connect")

            else:
                connection_manager(bs_node,connection,mode="connect",inout="input")
                connection_manager(bs_node_n,connection,mode="connect")
    except:
        print(f"Error")
    finally:
        cmds.undoInfo(cck=1,cn="copy_blendShape_undo")  

class copy_bs_main_ui(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()  # Properly initialize parent
        self.setWindowFlags(self.windowFlags() | QtCore.Qt.WindowStaysOnTopHint)
        self.setWindowTitle("COPY_BLENDSHAPE")
        self.resize(200, 200)

        # Layout
        footer = QtWidgets.QVBoxLayout()
        
        # Button
        self.duplicate_btn = QtWidgets.QPushButton("duplicate_blendShape")
        self.replace_btn = QtWidgets.QPushButton("repalce_blendShape")
        self.copy_b_btn = QtWidgets.QPushButton("copy_blendShape")
        self.copy_c_btn = QtWidgets.QPushButton("copy_connection")
        self.copy_p_btn = QtWidgets.QPushButton("copy_print")
        self.paste_p_btn = QtWidgets.QPushButton("paste_print")
        footer.addWidget(self.duplicate_btn)
        footer.addWidget(self.replace_btn)
        footer.addWidget(self.copy_b_btn)
        footer.addWidget(self.copy_c_btn)
        footer.addWidget(self.copy_p_btn)
        footer.addWidget(self.paste_p_btn)
        # Set layout to the widget
        self.setLayout(footer)

        self.duplicate_btn.clicked.connect(self._duplicate_btn)
        self.replace_btn.clicked.connect(self._replace_btn)
        self.copy_b_btn.clicked.connect(self._copy_b_btn)
        self.copy_c_btn.clicked.connect(self._copy_c_btn)
        self.copy_p_btn.clicked.connect(self._copy_p_btn)
        self.paste_p_btn.clicked.connect(self._paste_p_btn)

    def _duplicate_btn(self):
        copy_bs(mode="duplicate")
        print("duplicate_blendShape")
    def _replace_btn(self):
        copy_bs(mode="repalce")
        print("repalce_blendShape")
    def _copy_b_btn(self):
        copy_bs(mode="no_connection")
        print("copy_blendShape")
    def _copy_c_btn(self):
        copy_bs(mode="only_connection")
        print("copy_connection")
    def _copy_p_btn(self):
        copy_paster(mode="copy")
    def _paste_p_btn(self):
        copy_paster(mode="paste")

def copy_bs_ui():
    global ui
    try:
        ui.close()
        ui.deleteLater()
    except:
        pass
    ui = copy_bs_main_ui()
    ui.show()

# Starting points
def transfer_blendShape():
    copy_bs_ui()
if __name__ == "__main__":
    copy_bs_ui()

def onMayaDroppedPythonFile(*args):
    copy_bs_ui()