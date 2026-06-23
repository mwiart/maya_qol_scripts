"""
transfer blendShape

Author: Mathis WIART
Email: wiartmathis.cg@gmail.com
Version: 1.0
Date: 2026-06-23

Description:
Run the script to rebuild every blendShapes 

"""

import maya.cmds as cmds

def get_blendShapes(mesh:str)->list[str]:
    deformers = cmds.findDeformers(mesh)
    blendshape = cmds.ls(deformers,type="blendShape")

    return blendshape

def get_target_shapes(blendShape:str)->list[str]:

    targets = cmds.blendShape(blendShape, q=True, t=True)
    return targets


def get_sel():
    selection = cmds.ls(sl=1,type="transform")
    print(selection)
    return selection[0]

def create_msh(copy_mesh,blendShape,targets):

    for index,target in enumerate(targets):
        
        nameing = target.split(".")[-1]
        cmds.blendShape(blendShape,w=(index,0.1),e=1)
        cmds.refresh()
        cmds.blendShape(blendShape,w=(index,1),e=1)
        cmds.refresh()
        cmds.duplicate(copy_mesh,n=f"{nameing}")[0]
        cmds.refresh()
        cmds.blendShape(blendShape,w=(index,0),e=1)
        cmds.refresh()

def BlendShape_to_mesh():
    copy_mesh=get_sel()
    # get all info from the blendShape of the first selected mesh
    blendShapes = get_blendShapes(copy_mesh)

    for blendShape in blendShapes:
        targets = get_target_shapes(blendShape)
        create_msh(copy_mesh,blendShape,targets)



if __name__ == "__main__":
    BlendShape_to_mesh()

def onMayaDroppedPythonFile(*args):
    BlendShape_to_mesh()