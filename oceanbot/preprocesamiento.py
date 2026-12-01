"""Preprocesamiento de texto de OceanBot.

El MISMO codigo se usa en entrenamiento, evaluacion e inferencia (chatbot),
de modo que la transformacion sea consistente (requisito 3.3.5).

Pasos:
  1. Normalizacion: minusculas, eliminacion de acentos (conserva la "n con tilde"),
     colapso de espacios.
  2. Limpieza: se eliminan signos de puntuacion/simbolos (¿?¡!.,;:...) y se
     conservan letras y digitos.
  3. Tokenizacion: separacion por expresion regular sobre letras/digitos.
  4. Filtrado de palabras vacias (stopwords) SIN eliminar interrogativos
     (que, como, por, donde, cuando, cual...), porque aportan la señal de
     intencion ("¿Como se forman?" vs. "¿Donde viven?").
  5. Reduccion ligera de plurales (stemming simple por reglas), para que
     "tiburones"/"tiburon" o "corrientes"/"corriente" compartan caracteristica.
"""
import re
import unicodedata

# Palabras vacias de alta frecuencia. NO se incluyen interrogativos.
STOPWORDS = frozenset("""
el la los las un una unos unas lo al del de y e o u a en con sin sobre entre
es son ser se su sus mi mis tu tus me te nos le les
ese esa esos esas este esta estos estas eso esto
hay muy mas
""".split())

_RE_TOKEN = re.compile(r"[a-zñ0-9]+")


def normalizar(texto: str) -> str:
    """Minusculas + quitar acentos (conserva ñ) + quitar puntuacion."""
    texto = str(texto).lower().strip()
    texto = texto.replace("ñ", "\0")            # proteger la ñ
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    texto = texto.replace("\0", "ñ")
    texto = re.sub(r"[^a-zñ0-9\s]", " ", texto)  # puntuacion y simbolos
    return re.sub(r"\s+", " ", texto).strip()


def tokenizar(texto_normalizado: str):
    return _RE_TOKEN.findall(texto_normalizado)


def reducir_plural(token: str) -> str:
    """Stemming ligero: elimina marcas de plural en espanol."""
    if len(token) <= 3:
        return token
    if token.endswith("ces"):                    # peces -> pez
        return token[:-3] + "z"
    if token.endswith("es") and len(token) > 4 and token[-3] in "rnldzj":
        return token[:-2]                        # tiburones -> tiburon, abisales -> abisal
    if token.endswith("s") and not token.endswith("ss"):
        return token[:-1]                        # mareas -> marea
    return token


def preprocesar_tokens(texto: str, quitar_stopwords=True, reducir=True):
    tokens = tokenizar(normalizar(texto))
    if quitar_stopwords:
        tokens = [t for t in tokens if t not in STOPWORDS]
    if reducir:
        tokens = [reducir_plural(t) for t in tokens]
    return tokens


def preprocesar(texto: str) -> str:
    """Devuelve el texto preprocesado como cadena de tokens separados por espacio.

    Es la funcion que se pasa a TfidfVectorizer(preprocessor=...).
    """
    return " ".join(preprocesar_tokens(texto))
