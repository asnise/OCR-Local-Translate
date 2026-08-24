import ctypes

def set_click_through(hwnd: int, enable: bool):
    """
    Toggles the WS_EX_TRANSPARENT style on a Win32 window to allow mouse click-through.
    """
    GWL_EXSTYLE = -20
    WS_EX_TRANSPARENT = 0x00000020
    WS_EX_LAYERED = 0x00080000

    user32 = ctypes.windll.user32
    style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)

    if enable:
        style |= (WS_EX_TRANSPARENT | WS_EX_LAYERED)
    else:
        style &= ~WS_EX_TRANSPARENT
        
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
