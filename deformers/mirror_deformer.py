"""
mirror deformer

Author: Mathis WIART
Email: wiartmathis.cg@gmail.com
Version: 2.1
Date: 2026-06-23

Description:
Refactor of the original "cluster_simple_mirror".

!!
Tool assumes mirrored topology but does not require perfectly symmetrical indices.
Mirroring is computed using closestPointOnMesh based on mirrored local position.
!!

naming_convention = {
    "x": ["_L","_R"],
    "y": ["_F","_B"],
    "z": ["_Up","_Dn"]

Features:
- Copy opposite clusters beyond the mirror plane
- Maya API weighting support for Maya 2024+
- Cleaned UI
- Cluster-based mirroring system

Notes:
- Deformers other than clusters may require additional user input.
- Only work with meshs
"""

import maya.mel
import maya.cmds as cmds
import re 
import maya.api.OpenMaya as om
import maya.api.OpenMayaAnim as oma

#Functions for Maya API
def get_DGnode_Mobject(node:str) -> om.MObject:

    sel = om.MSelectionList()
    sel.add(node)

    return sel.getDependNode(0)

def get_DAG_path(node:str) -> om.MDagPath:

    sel = om.MSelectionList()
    sel.add(node)

    return sel.getDagPath(0)

def get_component_Mobject(component:list[int]) -> om.MObject:

    comp_fn = om.MFnSingleIndexedComponent()
    vtx_comp = comp_fn.create(om.MFn.kMeshVertComponent)
    comp_fn.addElements(component)

    return vtx_comp

def paste_cluster_weight(cluster: str, mesh: str, vertexWeight: dict):
    """
    Set weights on a cluster deformer for specified vertices.
    Method based on maya Version >2024
    
    Parameters:
    - cluster (str): Cluster deformer name, 'cluster1'
    - mesh (str): Mesh name, 'pCube1'
    - vertexWeight (dict{vertex,weight}):Vertex and corresponding weighting
    """
    if not vertexWeight:
        return

    if check_maya_above2024() and cmds.nodeType(cluster) =="cluster" :

        cluster_obj = get_DGnode_Mobject(cluster)
        cluster_fn = oma.MFnWeightGeometryFilter(cluster_obj)

        geo_path = get_DAG_path(mesh)

        vtx_comp = get_component_Mobject(list(vertexWeight.keys()))
        weight_array = om.MFloatArray(list(vertexWeight.values()))

        cluster_fn.setWeight(geo_path, vtx_comp, weight_array)

    else:
        for vertex ,weight in vertexWeight.items():
            cmds.percent(cluster,f"{mesh}.vtx[{vertex}]",value=weight)

# -----
def check_maya_above2024():
    version_str = cmds.about(version=True)
    version_num = int(version_str.split(".")[0])
    if version_num >= 2024:
        # maya 2024 or newer
        return 1
    else:
        # maya below 2024
        cmds.warning("Maya below version 2024 fall back to cmds (not API) for weighting")
        return 0

# -----
def add_influence(paste_cluster,exist,vertex_map,copy_cluster):
    vertex = []
    for data in vertex_map.values():
        vertex.append(data["opposite"])
    if not exist:
        deformer_type = cmds.nodeType(copy_cluster)

        deformer = cmds.deformer(vertex,type=deformer_type,n=paste_cluster)[0]

        if deformer_type == "cluster":
            handle_shape = cmds.createNode("clusterHandle",n=f"{deformer}HandleShape")
            handle_transform = cmds.listRelatives(handle_shape,ap=1)[0]
            cmds.connectAttr(f"{handle_transform}.worldMatrix",f"{deformer}.matrix")
            cmds.connectAttr(f"{handle_shape}.clusterTransforms",f"{deformer}.clusterXforms")
    else:
        cmds.deformer(paste_cluster, edit=True, geometry=vertex)

def remove_influence(paste_cluster,mesh):
    cmds.deformer(paste_cluster, edit=True,remove=True, geometry=mesh)

def add_weighting_to_map(cluster,vertex_map):
    
    combined_weight = cmds.percent(cluster,list(vertex_map.keys()), query=True, value=True)
    for vertice,weight in zip(list(vertex_map.keys()),combined_weight):
        vertex_map[vertice]["weight"]=weight
    return vertex_map

def build_vertex_map(parameter,mesh,vertex):
    opposite_vtx = {}
    clpom = cmds.createNode("closestPointOnMesh")
    cmds.connectAttr(mesh + ".worldMesh[0]", clpom + ".inMesh")
    for vetrice in vertex:
        pose=cmds.xform(vetrice,q=1,t=1)
        if not check_good_side(parameter,pose):
            continue
        opposite_pose = get_opposite_pose(parameter,pose)
                
        cmds.setAttr(clpom + ".inPositionX", opposite_pose[0])
        cmds.setAttr(clpom + ".inPositionY", opposite_pose[1])
        cmds.setAttr(clpom + ".inPositionZ", opposite_pose[2])

        closest_vtc_id = cmds.getAttr(clpom + ".closestVertexIndex")
        closest_vtc = f"{mesh}.vtx[{closest_vtc_id}]"
        opposite_vtx[vetrice]={"pose":pose,
                               "opposite":closest_vtc}
    cmds.delete(clpom)
    return opposite_vtx

def weighted_vertex(mesh,cluster):
    deformed_vtx = cmds.deformer(cluster,q=1,components=1)
    mesh_vtx = [c for c in deformed_vtx if c.startswith(f'{mesh}.')]
    return cmds.ls(mesh_vtx,fl=1)

def check_good_side(parameter,pose):
    if parameter["method"] != "mirror":
        return True
    axis_value = 0
    if parameter["axis"] == "x":
        axis_value =pose[0]
    elif parameter["axis"] == "y":
        axis_value =pose[1]
    elif parameter["axis"] == "z":
        axis_value =pose[2]
    else:
        axis_value =pose[0]

    if parameter["side"]== "+" and axis_value > 0:
        return True
    elif parameter["side"]== "-" and axis_value < 0:
        return True
    else:
        return False
# -----
def get_mirror_cluster(parameter,cluster):
    if parameter["method"] != "mirror":
        naming_convention = {
            "x": ["_L","_R"],
            "y": ["_F","_B"],
            "z": ["_Up","_Dn"]
        }
        if parameter["side"] == "-":
            mirror_name = {axis: names[::-1] for axis, names in naming_convention.items()}
        else:
            mirror_name = naming_convention.copy()

        side_rename = mirror_name[parameter["axis"]]

        if side_rename[0] in cluster:
            cluster_mirror_name = cluster.replace(side_rename[0],side_rename[1])
        else:
            cluster_mirror_name = cluster+side_rename[1]

        if cmds.objExists(cluster_mirror_name):
            print(f"Copy {cluster} -> {cluster_mirror_name}")
            cluster_exist =1
        else:
            print(f"cluster not found default name {cluster_mirror_name}")
            cluster_exist =0
    else :
        cluster_mirror_name=cluster
        cluster_exist=1

    return cluster_mirror_name,cluster_exist

def get_indices(mesh,mesh_vtx):
    mesh_vtx_fl = cmds.ls(mesh_vtx,fl=1)
    indices_list = [int(re.findall(r'\[(.*?)\]', c)[0]) for c in mesh_vtx_fl]
    return  indices_list

def get_opposite_pose(parameter,pose):
    opposite =[]
    if parameter["axis"] == "x":
        opposite =[pose[0]*-1,pose[1],pose[2]]
    elif parameter["axis"] == "y":
        opposite =[pose[0],pose[1]*-1,pose[2]]
    elif parameter["axis"] == "z":
        opposite =[pose[0],pose[1],pose[2]*-1]
    else:
        opposite =[pose[0]*-1,pose[1],pose[2]]

    return opposite
# -----
def mirror_cluster(parameter:dict,mesh:str,clusters:list):

    gMainProgressBar = maya.mel.eval('$tmp = $gMainProgressBar')
    cmds.progressBar(gMainProgressBar,edit=True,beginProgress=True,isInterruptable=True,status='Mirror cluster ...',maxValue=len(clusters))

    for cluster in clusters:

        cmds.progressBar(gMainProgressBar,status=f"Working with {cluster}", edit=True, step=1)

        if cmds.progressBar(gMainProgressBar, query=True, isCancelled=True):
            return
    
        vertex = weighted_vertex(mesh,cluster)
        vertex_map = build_vertex_map(parameter,mesh,vertex)
        print(f"vertex_map {cluster} -> {vertex_map}")
        if not vertex_map:
            
            continue
        vertex_map=add_weighting_to_map(cluster,vertex_map)
        print(f"vertex_map with weight {cluster} -> {vertex_map}")
        opposite_vertex_weight_map ={}

        for keys in vertex_map:
            opposite_vertex_weight_map[get_indices(mesh,vertex_map[keys]["opposite"])[0]]=vertex_map[keys]["weight"]

        paste_cluster,exist = get_mirror_cluster(parameter,cluster)

        cmds.progressBar(gMainProgressBar,status=f"Working with {cluster} -> {paste_cluster}", edit=True)
        if exist and parameter["method"] == "opposite":
            remove_influence(paste_cluster,mesh)

        add_influence(paste_cluster,exist,vertex_map,cluster)
        paste_cluster_weight(paste_cluster,mesh,opposite_vertex_weight_map)

    cmds.progressBar(gMainProgressBar, edit=True, endProgress=True)

def cluster_choice_dialog(parameter):
    mesh = cmds.ls(sl=True)[0]

    deformers = []
    for d in cmds.ls(cmds.listHistory(mesh), type="geometryFilter"):
        if cmds.nodeType(d) not in ["skinCluster", "blendShape"]:
            deformers.append(d)

    window_name = "user_choice"
    list_name = "choice_list"

    if cmds.window(window_name, exists=True):
        cmds.deleteUI(window_name)
        cmds.windowPref(window_name, remove=True)

    window = cmds.window(window_name, title="User Choice", widthHeight=(250, 350), sizeable=True)

    def _close_window(*_):
        if cmds.window(window, exists=True):
            cmds.deleteUI(window)

    def _query_selection(*_):
        return cmds.textScrollList(list_name, q=True, selectItem=True)

    def _on_ok(*_):
        selection = _query_selection()
        mirror_cluster(parameter,mesh,selection)
        _close_window()

    first_pan = cmds.paneLayout(configuration='horizontal2')
    cmds.paneLayout(first_pan, e=True, paneSize=(1, 0, 80))
    cmds.paneLayout(first_pan, e=True, paneSize=(2, 0, 10))

    cmds.textScrollList(list_name, numberOfRows=8, allowMultiSelection=True)

    second_pan = cmds.paneLayout(configuration='vertical2')
    cmds.paneLayout(second_pan, e=True, paneSize=(1, 35, 0))
    cmds.paneLayout(second_pan, e=True, paneSize=(2, 30, 0))

    cmds.button(label="OK", command=_on_ok)
    cmds.button(label="Cancel", command=_close_window)

    # Populate list
    for item in deformers:
        cmds.textScrollList(list_name, e=True, append=item)

    cmds.showWindow(window)

def mirror_deformer():
    win = 'cluster_mirror_win'
    if cmds.window(win, exists=True):
        cmds.deleteUI(win)

    cmds.window(win, title='Cluster Mirror', sizeable=False)
    cmds.columnLayout(adj=True, rs=6)

    cmds.frameLayout(label='AXIS', mw=6, mh=4, cll=False)
    axis_grp = cmds.radioButtonGrp(nrb=3, la3=['X', 'Y', 'Z'], sl=1)
    sign_grp = cmds.radioButtonGrp(nrb=2, la2=['+ to -', '- to +'],      sl=1)
    cmds.setParent('..')

    cmds.frameLayout(label='METHOD', mw=6, mh=4, cll=False)
    method_grp = cmds.radioButtonGrp(nrb=2, la2=['Opposite', 'Mirror'], sl=1)
    cmds.setParent('..')

    btn_row = cmds.rowLayout(nc=2, cw2=(80, 80), adj=2)
    ok_btn = cmds.button(l='OK', w=80)
    cmds.button(l='Cancel', w=80, c=lambda *_: cmds.deleteUI(win))
    cmds.setParent('..')

    def _on_ok(*_):
        axis  = ['x','y','z'][cmds.radioButtonGrp(axis_grp,  q=True, sl=True)-1]
        sign  = ['+','-'][cmds.radioButtonGrp(sign_grp,  q=True, sl=True)-1]
        method   = ['Side','mirror'][cmds.radioButtonGrp(method_grp, q=True, sl=True)-1]
        parameter={"axis":axis,"side":sign,"method":method}
        
        cluster_choice_dialog(parameter)

    cmds.button(ok_btn, e=True, c=_on_ok)

    cmds.showWindow(win)

def onMayaDroppedPythonFile(*args):
    mirror_deformer()
    
if __name__ == "__main__":
    mirror_deformer()


