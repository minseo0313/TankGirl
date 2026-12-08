# 설정 pickle(_<프로젝트>_track.pickle, _TS.pickle)을 안전하게 읽음.
# 실행 파일은 sudo(root)로 돌고 data/ 는 사용자 소유라, 보통 pickle.load 는 바뀐 파일 안의 코드를 root 로 실행할 수 있음.
# 여기서는 숫자·문자·리스트 같은 기본 값(과 numpy 숫자)만 허용하고 나머지 객체는 거부함.
import pickle

ALLOWED = {('numpy', 'dtype'), ('numpy.core.multiarray', 'scalar'), ('numpy._core.multiarray', 'scalar')}


class _PlainUnpickler(pickle.Unpickler):
    def find_class(self, module, name):
        if (module, name) in ALLOWED:
            return super().find_class(module, name)
        raise pickle.UnpicklingError('허용하지 않는 객체: %s.%s' % (module, name))


def loadPlain(path, minLen):
    '''기본 값만 담긴 리스트를 읽음. 형식이 틀리면 ValueError (호출하는 쪽에서 기본값으로 계속).'''
    with open(path, 'rb') as f:
        d = _PlainUnpickler(f).load()
    if not isinstance(d, (list, tuple)) or len(d) < minLen:
        raise ValueError('값이 %d개 이상인 리스트가 아님' % minLen)
    return d


if __name__ == '__main__':          # 자체 시험: python3 lib/plain_pickle.py
    import os, tempfile
    tmp = os.path.join(tempfile.mkdtemp(), 't.pickle')
    with open(tmp, 'wb') as f: pickle.dump([1, 2, 3, 4, True, False, 7], f)
    assert loadPlain(tmp, 7)[6] == 7
    with open(tmp, 'wb') as f: pickle.dump([os.system], f)      # 함수 참조가 든 파일은 거부
    try: loadPlain(tmp, 1); assert False
    except pickle.UnpicklingError: pass
    with open(tmp, 'wb') as f: pickle.dump([1, 2], f)
    try: loadPlain(tmp, 7); assert False
    except ValueError: pass
    print('plain_pickle 자체 시험 통과')
