from .PeakFit import PeakFit

def main():
    import sys
    import tango.server

    args = ["PeakFit"] + sys.argv[1:]
    tango.server.run((PeakFit,), args=args)
