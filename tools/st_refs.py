"""Smalltalk references by object index. Slot numbers are zero based."""
import struct
from collections import defaultdict

STRING, ASSOC, SYMBOL = 10, 374, 380

# IM rows retained for reconstruction. Runtime identifiers, numeric formatter
# glyphs, rating marks and separators. Object 5352 amid the digits is a label.
FORMAT_DATA = {2581, 2767, 2772, 2777, 2782, 2788, 2794, 2798, 2803, 2810, 2815,
               2820, 2825, 3474, 3483, 3500, 3940, 4049, 5176, 5203, 5313, 5348,
               5363, 5412, 6365, 8216, 5351, *range(5353, 5362), *range(5516, 5526), 5528, 5529,
               *range(8084, 8090),
               # 5655 movie genre -> reaction indices
               3160, 3164, 3170, 3176, 3181, 3187, 3193, 3197, 3204, 3210}


def slots(obj):
    if obj.flags & 0x80:
        body = obj.data[4:4 + 4 * obj.data[2]]
    elif obj.flags & 0x40:
        body = obj.data
    else:
        return []
    # Odd small integers and tagged immediate points are not object pointers.
    return [(w - 0x10000) // 8 if w >= 0x10000 and w & 7 == 0 else None
            for w, in struct.iter_unpack("<I", body)]


def pushed_literals(method):
    """Literal slots pushed as values, including symbols also used as selectors."""
    data = method.data
    pc = 4 + 4 * data[2]
    while pc < len(data):
        op = data[pc]
        pc += 1
        if 0x20 <= op < 0x40:
            yield op - 0x20
        elif 0x80 <= op <= 0x86:
            operand = data[pc]
            if op == 0x80 and 0x80 <= operand < 0xc0:
                yield operand & 63
            wide = op in (0x81, 0x82) and 0x80 <= operand < 0xc0
            pc += 2 if op in (0x84, 0x86) or wide else 1
        elif 0xa0 <= op < 0xb0:
            pc += 1


class References:
    def __init__(self, objects):
        self.objects = objects
        self.refs = defaultdict(list)
        self.methods = {}
        self.selectors = set()
        self.variables = set()
        self.classes = set()
        for i, obj in enumerate(objects):
            links = slots(obj)
            for n, target in enumerate(links):
                if target is not None and target != 1:
                    self.refs[target].append((i, n))
            if not obj.flags & 0x40 or len(links) < 10:
                continue
            meta = obj.cls == 373
            if not meta and objects[obj.cls].cls != 373:
                continue
            name = slots(objects[links[9]])[9] if meta else links[9]
            self.classes.add(name)
            self.variables.update(slots(objects[links[7]]))
            selectors = slots(objects[links[2]])
            self.selectors.update(selectors)
            for sel, method in zip(selectors, slots(objects[links[3]]), strict=True):
                if method and method != 1:
                    self.methods[method] = sel

    def text(self, index):
        return self.objects[index].data.decode('cp932')

    def uses(self, index):
        """Object:slot for each non-intern reference, distinguishing literal pushes."""
        for parent, slot in self.refs[index]:
            if parent in (2500, 9749):
                continue
            obj = self.objects[parent]
            link = f'{parent}:{slot}'
            if parent in self.methods:
                kind = 'push' if slot in pushed_literals(obj) else 'send/variable'
                yield f'{link} {kind} {self.text(self.methods[parent])}'
            elif obj.cls == ASSOC:
                yield f'{link} {"key" if slot == 0 else "value"}'
            else:
                yield link

    def display_symbols(self):
        """Audit of display tables and selector literals used as labels on this dump."""
        # The eight name symbols double as encodedBy entries 0x30..0x37.
        labels = {i: 'name' for i in slots(self.objects[5373])[16:24]}
        for box, tables in {
            'date': (5651, 5653, 5655, 5657, 5956),
            'profile': (5457, 6067),
            'choice': (7756, 7813, 7867, 7945, 8253, 8254, 8255, 8256, 8259, 8308),
        }.items():
            for table in tables:
                for index in slots(self.objects[table]):
                    labels[index] = box
        for table in (7109, 7463):
            for assoc in slots(self.objects[table]):
                labels[slots(self.objects[assoc])[0]] = 'shop'
        # Pushed labels that also have entries in method dictionaries.
        for method, indices in {
            7490: (5206, 5152), 7702: (5152,), 7606: (2849, 2869),
            7607: (3122,), 7608: (2605,), 7628: (2905,),
            7725: (4162,), 7727: (5142,),
        }.items():
            literals = slots(self.objects[method])
            pushed = {literals[n] for n in pushed_literals(self.objects[method])}
            if not pushed.issuperset(indices):
                raise ValueError(f'unexpected display literals in method {method}')
            for index in indices:
                labels[index] = 'profile'
        # Player>>雑談: (7799) offers zTypes 200..207, 209 and 210 as choices.
        # The parallel byte arrays exclude event names, even without punctuation.
        for table in (9558, 9580, 9601, 9622, 9643, 9664):
            types = self.objects[table + 1].data
            for index, kind in zip(slots(self.objects[table]), types, strict=True):
                if 200 <= kind <= 207 or kind in (209, 210):
                    labels[index] = 'topic'
        return labels

    def audit(self):
        labels = self.display_symbols()
        for i, obj in enumerate(self.objects):
            if obj.flags or obj.cls not in (STRING, SYMBOL):
                continue
            if obj.data.isascii():
                role = 'ASCII'
            elif i in self.variables:
                role = 'instance variable'
            elif i in self.classes:
                role = 'class'
            elif i in (2520, 5559, 5560, 5561, 5562):
                role = 'punctuation parser'
            elif 5312 <= i <= 5341 and obj.cls == STRING:
                role = 'asInteger comparison'
            elif i in labels:
                role = labels[i]
            elif i in self.selectors:
                role = 'selector'
            elif any(parent == 5373 for parent, _ in self.refs[i]):
                role = 'dictionary'
            elif obj.cls == STRING:
                role = 'string'
            elif i in (3283, 3286, 3289, 3376, 3380, 3383, 3509, 3534, 3540, 3547,
                       3979, 3982, 4323, 4863, 4873, 2734, 5126):
                role = 'state'
            elif all(self.objects[p].cls == ASSOC and n == 0
                     for p, n in self.refs[i] if p not in (2500, 9749)) and i != 5346:
                role = 'global key'
            else:
                role = 'symbol'
            yield i, role


DATA = {'ASCII', 'instance variable', 'class', 'punctuation parser', 'asInteger comparison',
        'selector', 'dictionary', 'state', 'global key'}
