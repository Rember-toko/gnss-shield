"""Launch the college demonstration on its own loopback port."""
from launch import ROOT, main

if __name__ == '__main__':
    raise SystemExit(main(ROOT / 'src/gnss_shield/mission/app.py', 8503))
