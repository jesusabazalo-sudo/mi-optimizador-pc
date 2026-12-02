import optimizador


class FakeProc:
    def __init__(self, pid, name):
        self.info = {'pid': pid, 'name': name}
        self.terminated = False

    def terminate(self):
        self.terminated = True

    def wait(self, timeout=None):
        import psutil
        raise psutil.TimeoutExpired(timeout)

    def kill(self):
        self.terminated = True


# TEST 1: modo_juego mata en silencio los procesos de red sin preguntar
procs = [
    FakeProc(1, 'onedrive.exe'),
    FakeProc(2, 'googledrivefs.exe'),
    FakeProc(3, 'utorrent.exe'),
    FakeProc(4, 'epicwebhelper.exe'),
    FakeProc(5, 'chrome.exe'),
]

preguntas = []


def fake_preguntar(nombre):
    preguntas.append(nombre)
    return False  # usuario rechaza chrome


optimizador._preguntar_cerrar = fake_preguntar
optimizador.psutil.process_iter = lambda fields=None: iter(procs)

res1 = optimizador.modo_juego()
print('PREGUNTAS:', preguntas)
assert preguntas == ['chrome.exe'], preguntas
assert all(p.terminated for p in procs[:4]), 'los 4 de red deben cerrarse directo'
assert not procs[4].terminated, 'chrome no debe cerrarse si rechaza'
assert 'Total de procesos cerrados: 4' in res1, res1
print('TEST 1 OK: procesos de red cerrados directo; chrome solo con permiso')

# TEST 2: modo_aterrizaje ejecuta release, renew y flushdns con try/except
llamadas = []


class FakeResult:
    returncode = 0
    stdout = 'OK fake'
    stderr = ''


def fake_run(cmd, **kwargs):
    llamadas.append(cmd)
    return FakeResult()


optimizador.subprocess.run = fake_run
optimizador.limpiar_temporales = lambda: 1024 * 1024

res2 = optimizador.modo_aterrizaje()
print('LLAMADAS:', llamadas)
assert llamadas == [['ipconfig', '/release'], ['ipconfig', '/renew'], ['ipconfig', '/flushdns']], llamadas
assert 'Conexión IP renovada con el router' in res2, res2
assert '1.00 MB' in res2, res2
print('TEST 2 OK: release + renew + flushdns ejecutados y string de resultado actualizado')

# TEST 3: si renew falla (returncode != 0), el string lo reporta honestamente
class FakeFail(FakeResult):
    returncode = 1
    stdout = ''
    stderr = 'error de permisos'


def fake_run_fail(cmd, **kwargs):
    if '/renew' in cmd:
        return FakeFail()
    return FakeResult()


optimizador.subprocess.run = fake_run_fail
res3 = optimizador.modo_aterrizaje()
assert 'Conexión IP renovada con el router' not in res3, res3
assert 'No se pudo renovar la IP' in res3, res3
print('TEST 3 OK: fallo de renew reportado sin crashear')

print('TODOS LOS TESTS PASARON')