"""What was done to the pictures, in words. An edit keeps all the pictures as they are after it: going back is immediate."""
from .language import txt
TOOLS = {}; GROUPS = {}       # the shared window opens tools from this table: here, everything is in the settings of the picture
DONE = dict(add='“{picture}” added', move='“{picture}” moved', size='Size of “{picture}”', angle='“{picture}” turned', opacity='Opacity of “{picture}”', folds='Folds on “{picture}”', soft='Edges of “{picture}”', finish='Finish of “{picture}”', flip='“{picture}” mirrored', only='Fabric of “{picture}”', holes='Holes under “{picture}”', replace='“{picture}” replaced', copy='“{picture}” copied', delete='“{picture}” removed', order='“{picture}” brought to the front', rename='“{picture}” renamed')


def describe(op, names=None): return txt(DONE[op['what']], picture=op['name'])
