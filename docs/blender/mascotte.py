# L'icône du mod et la bannière du README, rendues avec Blender. Depuis la racine du dépôt :
#   uv run --python 3.13 --with bpy==5.3.1,numpy,scipy,pillow docs/blender/mascotte.py
import sys, tempfile, subprocess
from pathlib import Path
from kit import *
from PIL import ImageDraw

ROOT = Path(__file__).resolve().parents[2]

def mascotte(x=0., hat=None, happy=False):
    corps, fonce, oeil = mat('#D97757', .34, .5), mat('#B85F44', .42, .35), mat('#1F1E1D', .2, 1)
    box((x, 0, 1.05), (2.0, 1.15, 1.0), corps, .17)
    for dx in (-.72, -.36, .36, .72): box((x + dx, 0, .34), (.22, .5, .46), fonce, .07)
    for dx in (-.42, .42):
        if happy: tube([(x + dx - .17, -.6, 1.12), (x + dx, -.62, 1.36), (x + dx + .17, -.6, 1.12)], .05, oeil)
        else:
            box((x + dx, -.58, 1.2), (.21, .08, .36), oeil, .05)
            ball((x + dx - .04, -.63, 1.3), .045, mat('#FFFFFF', .2, 1))
    box((x - 1.13, 0, .92), (.36, .42, .24), corps, .08)
    box((x + 1.2, 0, 1.38), (.24, .42, .66), corps, .08, rot=(0, .55, 0))
    if hat == 'pirate':
        noir, blanc = mat('#1F2937', .5, .2), mat('#F8FAFC', .3, .5)
        lathe([(.001, 0), (1.02, 0), (1.0, .07), (.55, .14), (.001, .14)], (x, 0, 1.55), noir, sq=.6)
        lathe([(.001, 0), (.62, 0), (.55, .3), (.3, .46), (.001, .48)], (x, 0, 1.62), noir, sq=.6)
        ball((x, -.38, 1.94), .13, blanc)
        for dx in (-.05, .05): ball((x + dx, -.5, 1.95), .032, noir)
        for a in (-.35, .35): box((x, -.42, 1.74), (.52, .05, .065), blanc, .025, rot=(0, a, 0))
    if hat == 'magicien':
        lathe([(.001, 0), (.92, 0), (.9, .07), (.56, .1), (.36, .55), (.16, 1.0), (.001, 1.22)], (x, 0, 1.56), mat('#7C3AED', .45, .3), sq=.65)
        for dx, z, r in ((-.18, 1.95, .09), (.17, 2.2, .07), (.02, 2.45, .05)): ball((x + dx, -.3, z), r, mat('#FDE047', .25, 1))
    if hat == 'chef':
        blanc = mat('#F8FAFC', .5, .2)
        lathe([(.001, 0), (.55, 0), (.55, .42), (.001, .42)], (x, 0, 1.55), blanc, sq=.7)
        for dx, z, r in ((-.33, 2.1, .34), (.33, 2.1, .34), (0, 2.24, .42)): ball((x + dx, 0, z), r, blanc)

def lumiere():
    shadow_floor(.1); sun((-.5, -.7, .8), 3.2); world(.65)

def icone(out):
    mascotte(); lumiere()
    brut = tempfile.mkdtemp() + '/m.png'
    render(brut, 1024, 1024, 64, target=(0, 0, 1.0), dist=8.6, pitch=14, crop=False)
    haut, bas = np.array([49, 46, 129]), np.array([15, 23, 42])
    k = np.linspace(0, 1, 1024)[:, None, None]
    fond = Image.fromarray(np.repeat(haut * (1 - k) + bas * k, 1024, axis=1).astype('uint8')).convert('RGBA')
    masque = Image.new('L', (1024, 1024), 0); ImageDraw.Draw(masque).rounded_rectangle((0, 0, 1023, 1023), 220, fill=255)
    fond.putalpha(masque)
    sujet = Image.open(brut)
    carre = Image.new('RGBA', (1024, 1024)); carre.alpha_composite(fond); carre.alpha_composite(sujet)
    carre.putalpha(masque); carre.save(out)

def banniere(out):
    mascotte(-3.2, 'pirate'); mascotte(0, 'magicien', happy=True); mascotte(3.2, 'chef'); lumiere()
    render(str(out), 1600, 700, 64, target=(0, 0, 1.3), dist=23, pitch=13)

# Une scène Blender par image : chaque rendu a son propre processus.
if len(sys.argv) > 1: {'icone': icone, 'banniere': banniere}[sys.argv[1]](Path(sys.argv[2]))
else:
    for nom, cible in (('icone', ROOT / 'plugins/mascotte-du-jour/.claude-plugin/icon.png'), ('banniere', ROOT / 'docs/banner.webp')):
        subprocess.run([sys.executable, __file__, nom, str(cible)], check=True)
