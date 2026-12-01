from glob import glob
import json
from os.path import isfile
import sys


apks = sorted(name for name in glob('*.apk') if isfile(name))
if not apks:
    sys.exit('No debug APKs found')
print(json.dumps(apks))
