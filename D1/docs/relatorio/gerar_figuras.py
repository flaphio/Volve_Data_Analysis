"""As figuras do relatório agora são geradas, em inglês e com fontes grandes, por D1/docs/figuras_d1.py
(as mesmas do artigo do bloco e dos slides). Este arquivo só chama aquele script."""
import runpy, os
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "figuras_d1.py"), run_name="__main__")
