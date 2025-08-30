import interp as cat
import time

t = None

def start_measure(c, s, a, o):
	global t
	t = time.time()

def init_ct_module():
	return {
		'start': cat.EmulatedFunction(start_measure),
		'stop':  cat.EmulatedFunction(lambda c, s, a, o: s.push(time.time() - t)),
	}
