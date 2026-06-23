"""
copy deformer 

Author: Mathis WIART
Email: wiartmathis.cg@gmail.com
Version: 1.0.2
Date: 2026-06-23

Description:
Copy the weight of a deformer from one mesh to another using maya closest point methed
It suport nativeliy cluster but not garantee with other deformer type (latice,bend,etc..)
For maya 2024 and above maya API 2.0 is used for better performance and stability
but for older version of maya the script will use the maya command to set the weight

Notes:
- Only work with meshs
- You can call the function copy_cluster with the argument all=True to copy all deformers without the window
"""


__author__      = "Mathis WIART"
__email__       = "wiartmathis.cg@gmail.com"
__version__     = "1.0.2"
__date__        = "2026-06-23"  

import maya.cmds as cmds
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

#skin/deformer work
def set_cluster_weights(cluster: str, mesh: str, vtx_indices: list, weights: list):
    """
    Set weights on a cluster deformer for specified vertices.
    
    Parameters:
    - cluster (str): Cluster deformer name, 'cluster1'
    - mesh (str): Mesh name, 'pCube1'
    - vtx_indices (list[int]): List of vertex indices to set weights for
    - weights (list[float]): Weights to assign, one per vertex
    """
    if not vtx_indices or not weights:
        return
    cluster_obj = get_DGnode_Mobject(cluster)

    # init the cluster wieght function and attach the cluster
    cluster_fn = oma.MFnWeightGeometryFilter(cluster_obj)

    geo_path = get_DAG_path(mesh)
    vtx_comp = get_component_Mobject(vtx_indices)

    # Convert weights to MDoubleArray
    weight_array = om.MFloatArray(weights)

    # Set weights
    cluster_fn.setWeight(geo_path, vtx_comp, weight_array)

def set_skin_weights(mesh: str, vtx_indices: list, skin_cluster: str, joint: str, weights: list) -> None:

    """
    Set the skin wieght based on wieght list

    Parameters:
    - mesh (str): Mesh name, e.g., 'pCube1'
    - vtx_number (list[int]): List of vertex indices to modify, e.g., [0, 1]
    - skin_cluster (str): Skin cluster name, e.g., 'skinCluster1'
    - joint (str): Joint name to assign weights to, e.g., 'joint1'
    - weights (list[float]): List of weights, one per vertex. Must match len(vtx_number).

    """
    if not vtx_indices or not weights:
        return
    
    geo_path = get_DAG_path(mesh)
    skin_obj = get_DGnode_Mobject(skin_cluster)
    joint_path = get_DAG_path(joint)

    # Create MFnSkinCluster
    skin_fn = oma.MFnSkinCluster(skin_obj)

    # Get influence index for the joint
    joint_index = skin_fn.indexForInfluenceObject(joint_path)
    influence_index = om.MIntArray([joint_index])

    #Get the Mobject , for all the vertex 
    vtx_component = get_component_Mobject(vtx_indices)

    # Convert weights to MDoubleArray
    weight_array = om.MDoubleArray(weights)

    # Set weights
    skin_fn.setWeights(geo_path, vtx_component, influence_index, weight_array, False)

def get_cluster_weight(mesh:str,deformer:str) -> dict:
    """
    return Vtx,Value
    """

    # get the influanced component , base on selection 
    sel=cmds.ls(sl=1)
    cmds.select(cl=1)
    cmds.select(f"{mesh}.vtx[*]")
    zip_component =cmds.deformer(deformer,q=1,cmp=1,cms=1)
    if not zip_component:
        return 
    cmds.select(sel)
    component = cmds.ls(zip_component,fl=1)
    # querry weight based in component
    comp_weight=cmds.percent(deformer,component,q=1,v=1)
    weights = {}
    for vtx, w in zip(component, comp_weight):
        vtx_id = int(vtx.split("[")[-1][:-1])
        weights[vtx_id] = w

    return weights

def get_skin_weight(mesh: str, skin_cluster: str, joint: str) -> dict:

    mesh_path = get_DAG_path(mesh)
    skin_obj = get_DGnode_Mobject(skin_cluster)
    joint_path = get_DAG_path(joint)

    # SkinCluster function set
    skin_fn = oma.MFnSkinCluster(skin_obj)

    # Get influence index
    joint_index = skin_fn.indexForInfluenceObject(joint_path)

    # Get vertex count
    mesh_vtx_count = om.MFnMesh(mesh_path).numVertices

    vtx_component = get_component_Mobject(list(range(mesh_vtx_count)))
    weights = skin_fn.getWeights(mesh_path, vtx_component,joint_index)

    # assign wieght to the dict 
    list(weights)
    result = {}
    for vtx_id,weight in enumerate(weights):
        if weight:
            result[vtx_id]=weight
    
    return result

def assing_vtx_to_cluster(mesh:str,vtx,cluster:str)->None:
    vtx_components =[]
    for vertice in vtx:
        vtx_components.append(f"{mesh}.vtx[{vertice}]")

    cmds.deformer(cluster, edit=True, geometry=vtx_components)

#Main function 
def copy_cluster_main(mesh_copy:str,mesh_paste:str,cluster:str):
    
    # dup mesh to work with it 
    dup_mesh_copy = cmds.duplicate(mesh_copy)[0]
    dup_mesh_paste = cmds.duplicate(mesh_paste)[0]

    # querry cluster weight
    copy_cluster_weight = get_cluster_weight(mesh_copy,cluster)

    # check if weight found
    if not copy_cluster_weight: 
        cmds.warning(f"No weight found on cluster {cluster} , skipping...")
        cmds.delete((dup_mesh_copy,dup_mesh_paste))
        return
    
    # make an initiialze the skin on the dup mesh
    base_joint=cmds.joint(n="copy_cluster_base_joint")
    active_joint=cmds.joint(n="copy_cluster_active_joint",p=(0,0.1,0))

    skinCluster_copy = cmds.skinCluster(base_joint, dup_mesh_copy,toSelectedBones=True, bindMethod=0, skinMethod=0, normalizeWeights=0)[0]
    cmds.setAttr(skinCluster_copy+".envelope",0)
    cmds.skinCluster((skinCluster_copy),e=1,ai=active_joint,wt=0)

    # pass the cluster weight to skin wieght
    set_skin_weights(dup_mesh_copy,list(copy_cluster_weight.keys()),skinCluster_copy,active_joint,list(copy_cluster_weight.values()))

    # create the past mesh skin and copySkin from the copy mesh
    skinCluster_past = cmds.skinCluster(base_joint, dup_mesh_paste, toSelectedBones=True, bindMethod=0, skinMethod=0, normalizeWeights=0)[0]
    cmds.setAttr(skinCluster_past+".envelope",0)
    cmds.skinCluster((skinCluster_past),e=1,ai=active_joint,wt=0)
    cmds.copySkinWeights(ss=skinCluster_copy ,ds=skinCluster_past,noMirror=True, surfaceAssociation="closestPoint", influenceAssociation="closestJoint", nr=0)

    paste_skin_weight = get_skin_weight(dup_mesh_paste,skinCluster_past,active_joint)

    assing_vtx_to_cluster(mesh_paste,list(paste_skin_weight.keys()),cluster)

    set_cluster_weights(cluster,mesh_paste,list(paste_skin_weight.keys()),list(paste_skin_weight.values()))

    # cleanUp
    cmds.delete((dup_mesh_copy,dup_mesh_paste,base_joint,active_joint))

# UI for choice
def user_choice(mesh_copy:str,mesh_paste:str,choices:list,copy_all:str):

    window_name = "user_choice"
    list_name = "choice_list"


    def close(final_choice:list, *args):

        if cmds.window(window_name, exists=True):
            cmds.deleteUI(window_name)

        if cmds.progressWindow(q=True):
            cmds.progressWindow(endProgress=1)
            
        print("User selection choice : ", final_choice)

        if not final_choice:
            cmds.error("copy aborted by user",n=1)
            return
        final_choice.reverse()
        # Close any previous progress window
        if cmds.progressWindow(q=True, isVisible=True):
            cmds.progressWindow(endProgress=1)

        # Start progress window
        cmds.progressWindow(title="Copy Cluster",isInterruptable=True,status=f"Processing {final_choice[0]}",maxValue=len(final_choice))

        for i,choice in enumerate(final_choice):
            # double stop check ! 
            if cmds.progressWindow(query=True, isCancelled=True):
                cmds.progressWindow(endProgress=1)
                cmds.error("Copy aborted by user at cluster: " + choice)
                break

            else:
                print(f"Processing {choice}")
                copy_cluster_main(mesh_copy, mesh_paste, choice)

            if cmds.progressWindow(query=True, isCancelled=True):
                cmds.progressWindow(endProgress=1)
                cmds.error("Copy aborted by user at cluster: " + choice)
                break
            
            if i+1 != len(final_choice):
                cmds.progressWindow(edit=True,step=1,status=f"Processing {final_choice[i+1]}")
            # Handle user cancel


        print("Done")
        cmds.progressWindow(endProgress=1)



    def query_selection(*args):
        selected = cmds.textScrollList(list_name, query=True, selectItem=True)
        close(selected)



    # Check is all is passed
    if copy_all == True:
        close(choices)
        return
    # 
    #  Window setup
    #


    if cmds.window(window_name, exists=True):
        cmds.deleteUI(window_name)
        cmds.windowPref(window_name, remove=True)

    cmds.window(window_name, title="User Choice", widthHeight=(250, 350), sizeable=True)

    first_pan = cmds.paneLayout(configuration='horizontal2', po=1, st=1)
    cmds.paneLayout(first_pan, edit=True, paneSize=(1, 0, 80))
    cmds.paneLayout(first_pan, edit=True, paneSize=(2, 0, 10))

    cmds.textScrollList(list_name, numberOfRows=8, allowMultiSelection=True)

    second_pan = cmds.paneLayout(configuration='vertical3', po=1, st=1)
    cmds.paneLayout(second_pan, edit=True, paneSize=(1, 35, 0))
    cmds.paneLayout(second_pan, edit=True, paneSize=(2, 35, 0))
    cmds.paneLayout(second_pan, edit=True, paneSize=(3, 30, 0))

    cmds.button(label="OK", command=query_selection)
    cmds.button(label="ALL", command=lambda *args: close(choices))
    cmds.button(label="Cancel", command=lambda *args: close(""))

    cmds.showWindow(window_name)

    # Populate list
    for item in choices:
        cmds.textScrollList(list_name, edit=True, append=item)

# init , check user selection
def copy_deformer(*args, **kwargs):

    """
    U can use all=True , to copy all cluster without the window
    """

    copy_all = kwargs.get('all', None)

    sels = cmds.ls(sl=1,type="transform")
    version_str = cmds.about(version=True)
    version_num = int(version_str.split(".")[0])
    if version_num < 2024:
        cmds.error(f"Maya {version_num} is not supported. Please use Maya 2024 or newer.",n=1)
    
    if len(sels) < 2 :
        cmds.error("please select 2 meshs",n=1)
    elif len(sels) >2:
        cmds.warning("Only the first 2  meshs will be worked on",n=1)

    deformers = []
    for d in cmds.ls(cmds.listHistory(sels[0]), type="geometryFilter"):
        if cmds.nodeType(d) not in ["skinCluster", "blendShape","tweak"]:
            deformers.append(d)


    history = cmds.listHistory()
    clusters = cmds.ls(history, type='cluster')

    if not deformers:
        cmds.error("no deformer found , please select the copy and the past mesh",n=1)

    user_choice(sels[0],sels[1],deformers,copy_all)

def onMayaDroppedPythonFile(*args):
    copy_deformer(all=False)
    
if __name__ == "__main__":
    copy_deformer(all=False)
