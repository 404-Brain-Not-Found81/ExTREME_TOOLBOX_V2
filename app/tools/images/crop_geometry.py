"""Integer pixel geometry shared by crop controls and tests."""
def move_box(box, dx, dy, size):
    l,t,r,b = box; w,h = size
    dx = max(-l, min(w-r, dx)); dy = max(-t, min(h-b, dy))
    return l+dx,t+dy,r+dx,b+dy


def resize_box(box, width, height, size):
    l,t,r,b = box; w,h = size
    width = max(1,min(w,width)); height = max(1,min(h,height))
    x = max(0,min(w-width,round((l+r-width)/2)))
    y = max(0,min(h-height,round((t+b-height)/2)))
    return x,y,x+width,y+height


def drag_edges(box, edges, dx, dy, size):
    l,t,r,b = box; w,h = size
    if 'l' in edges: l = max(0,min(r-1,l+dx))
    if 'r' in edges: r = max(l+1,min(w,r+dx))
    if 't' in edges: t = max(0,min(b-1,t+dy))
    if 'b' in edges: b = max(t+1,min(h,b+dy))
    return l,t,r,b
