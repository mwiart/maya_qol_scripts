"""
Cluster clean tool

Author: Mathis WIART
Email: wiartmathis.cg@gmail.com
Version: 2.1
Date: 2026-06-23

Description:
Removes vertices with zero influence from clusters on a selected mesh.

Select the mesh and run the script
"""

import maya.cmds as cmds

def get_clusters(mesh):
    clusters = []
    history = cmds.listHistory(mesh, pruneDagObjects=True) or []  
    for node in history:
        if cmds.nodeType(node) == "cluster":
            clusters.append(node)
    return clusters

def clean_cluster():
    if len(cmds.ls(sl=1)) < 1:
        cmds.error("Please slect a mesh",n=1)
    mesh = cmds.ls(sl=1)[0]
    for cluster in get_clusters(mesh):
        all_vertex_for_cluster = cmds.cluster(cluster,q=1,cmp=1,)
        msh_vertex_for_cluster = []
        for x in range(len(all_vertex_for_cluster)):
            if mesh in all_vertex_for_cluster[x]:
                msh_vertex_for_cluster.append(all_vertex_for_cluster[x])

        cluster_flat = cmds.ls(msh_vertex_for_cluster,fl=1)
        to_remove_inf =[]

        for vertex in cluster_flat:

            vtx_v = cmds.percent(cluster,vertex,q=1,v=1)[0]

            if vtx_v == 0: 
                to_remove_inf.append(vertex)

        if to_remove_inf :
            print(f"removed if from cluster '{cluster}'")
            cmds.deformer(cluster, edit=1, remove=1, geometry=to_remove_inf)

        else:
            print(f"cluster {cluster} clean")

if __name__ == '__main__':
    clean_cluster()
    
def onMayaDroppedPythonFile(*arg):
    clean_cluster()