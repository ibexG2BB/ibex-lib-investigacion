"""F5-2a: fixed definitions for the COCONUT instances (written BEFORE converting, validating or screening them).

Reformulation groups and families of the 98 files of benchs/optim/coconutbenchmark-library2, decided from their
names only (CUTE / Hock-Schittkowski / COCONUT naming), never from any result.
"""
import hashlib, os, re

COCO_DIR = 'benchs/optim/coconutbenchmark-library2'   # relative to the repository root

# The four names that also exist in GLOBALLib (benchs/optim/*/*.bch). They were all run with V2 before
# (dualc1, launch: F4-2 E; ex2_1_7, ex2_1_8: development set), so they are used ONLY to validate the conversion.
SHARED_GLOBALLIB = {'dualc1': 'others/dualc1.bch', 'ex2_1_7': 'medium/ex2_1_7.bch',
                    'ex2_1_8': 'medium/ex2_1_8.bch', 'launch': 'medium/launch.bch'}

# reformulation groups (one representative per group): variant -> base problem
GROUP = {'3pk-borne': '3pk', 'mconcon': 'concon', 'hs100lnp': 'hs100', 'hs100mod': 'hs100', 'hs21mod': 'hs21',
         's365mod': 's365', 'modele_opti': 'model_opti', 'genhs28': 'hs28'}

# families beyond the group: same model with other data, or variants of one problem from the same source
FAMILY_EXPLICIT = {
    'dualc1': 'dualc', 'dualc2': 'dualc', 'dualc5': 'dualc', 'dualc8': 'dualc',
    'polak1': 'polak', 'polak2': 'polak', 'polak3': 'polak', 'polak4': 'polak', 'polak5': 'polak', 'polak6': 'polak',
    'makela3': 'makela', 'makela4': 'makela', 'prodpl0': 'prodpl', 'prodpl1': 'prodpl',
    'orthregb': 'orthreg', 'orthrege': 'orthreg', 'avgasa': 'avgas', 'avgasb': 'avgas',
    'eigencco': 'eig', 'eigmaxc': 'eig', 'eigminc': 'eig', 'disc2': 'disc', 'discs': 'disc',
    'himmelbk': 'himmel',   # merged with GLOBALLib himmel11/himmel16 (himmel16 is a development instance)
}

# families of the COCONUT set that have had contact with V1-vs-V2 comparisons through GLOBALLib instances
CONTACT_FAMILIES = {'dualc': 'dualc1 (F4-2 E)', 'himmel': 'himmel16 (desarrollo A, F3/F4-1 H)'}


def group(n):
    return GROUP.get(n, n)


def family(n):
    """Primary rule: every Hock-Schittkowski / Schittkowski problem number is its own family."""
    g = group(n)
    return FAMILY_EXPLICIT.get(n, FAMILY_EXPLICIT.get(g, g))


def family_hs_merged(n):
    """Sensitivity rule (pre-registered): all hs*, s365*, genhs28 in ONE family 'hs' (which has contact: hs071)."""
    f = family(n)
    return 'hs' if re.match(r'^(hs\d+|s\d+)$', f) else f


def suffixed(n):
    return group(n) != n


def sha(name):
    return hashlib.sha256((name + '.nl').encode()).hexdigest()


def holdout_key(fam):
    return hashlib.sha256(('F5-2|holdout|' + fam).encode()).hexdigest()


def names(root):
    return sorted(f[:-3] for f in os.listdir(os.path.join(root, COCO_DIR)) if f.endswith('.nl'))
