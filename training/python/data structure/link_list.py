"""
This module is created a link-list based on python dictionary.
Inside the one node there are address of the next node.
"""

node4= dict(name="alma", next=None)
node3 = dict(name="mit", next=node4)
node2 = dict(name="john", next=node3)
node1 = dict(name="veer", next=node2)


node0 = dict(name="new", next=node1)
node0 = dict(name="new", next=node1)

current_node = node0

while current_node != None:
    print(current_node["name"])
    current_node = current_node["next"]

