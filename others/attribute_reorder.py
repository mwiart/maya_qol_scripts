"""
attribute reorder

Author: Mathis WIART
Email: wiartmathis.cg@gmail.com
Version: 2.1
Date: 2026-06-23

Description:
Add a button on the channel box to reorder user define attribute up and down
"""


import maya.cmds as cmds

def del_attrs(node:str,attributes:list):
    for attribute in attributes:
        try:
            cmds.deleteAttr(f"{node}.{attribute}")
        except:
            print(f"{node}.{attribute} can't be deleted" )

def get_all_attribute(object:str)->list[str]:

    attributes = cmds.listAttr(object, ud=True )

    if not attributes :
        cmds.error("no user define attribute")
    return attributes

def get_chb_selection()->list:

    attr = cmds.channelBox( "mainChannelBox" , q=True, sma=True)

    if not attr:
        cmds.error("no attribute selected")
    return attr

def move_list_up(all_attr:list,sel_attr:list):

    first_idx = all_attr.index(sel_attr[0])
    
    if first_idx < 1 :
        cmds.error("attribute on top")

    buffer_list = all_attr[first_idx-1:]
    for solo_sel_attr in sel_attr:
        buffer_list.remove(solo_sel_attr)
    buffer_list.reverse()

    return buffer_list

def move_list_dn(all_attr:list,sel_attr:list):
    last_idx = all_attr.index(sel_attr[-1])
    buffer_list = all_attr[last_idx+2:]
    combiened =sel_attr + buffer_list
    combiened.reverse()
    return combiened

def move_attributes(move):

    # chuck move undo to reorder withtout breaking things , but crappy 
    cmds.undoInfo(openChunk=True, chunkName="attr_undo")
    
    selection=cmds.ls(sl=1)[0]

    all_attr = get_all_attribute(selection)
    sel_attr=  get_chb_selection()

    if "up" in move:
        reorder_attr = move_list_up(all_attr,sel_attr)
    else:
        reorder_attr = move_list_dn(all_attr,sel_attr)
    
    del_attrs(selection,reorder_attr)
    
    cmds.undoInfo(closeChunk=True)
    cmds.undo()

def attribute_reorder():
    layout = cmds.flowLayout(p="ChannelButtonForm", w=200,ann="testLayoutChanelBox")
    cmds.text("Attr order")
    cmds.iconTextButton( style='iconOnly', image1='item_up.png', label='sphere',c=lambda *_:move_attributes("up"))
    cmds.iconTextButton( style='iconOnly', image1='item_down.png', label='sphere',c=lambda *_:move_attributes("dn"))

if __name__ == "__main__":
    attribute_reorder()

def onMayaDroppedPythonFile(*args):
    attribute_reorder()