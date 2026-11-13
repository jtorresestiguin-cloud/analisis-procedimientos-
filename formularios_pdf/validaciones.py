"""Validaciones de campos.

Cada tipo puede tener:
  - JavaScript que se incrusta en el PDF (acciones de formato, pulsación y
    validación de Acrobat / lectores compatibles) para validar al rellenar.
  - Una función Python equivalente, útil para validar datos extraídos del PDF.
"""

from __future__ import annotations

import re

# ---------------------------------------------------------------------------
# JavaScript incrustado
# ---------------------------------------------------------------------------

_JS_NIF = r"""
var v = event.value.toUpperCase().replace(/[\s.\-]/g, '');
if (v !== '') {
  var ok = false, L = 'TRWAGMYFPDXBNJZSQVHLCKE';
  if (/^[0-9]{8}[A-Z]$/.test(v)) {
    ok = L.charAt(parseInt(v.substr(0, 8), 10) % 23) === v.charAt(8);
  } else if (/^[XYZ][0-9]{7}[A-Z]$/.test(v)) {
    var n = 'XYZ'.indexOf(v.charAt(0)) + v.substr(1, 7);
    ok = L.charAt(parseInt(n, 10) % 23) === v.charAt(8);
  } else if (/^[ABCDEFGHJNPQRSUVW][0-9]{7}[0-9A-J]$/.test(v)) {
    var s = 0;
    for (var i = 1; i <= 7; i++) {
      var d = parseInt(v.charAt(i), 10);
      if (i % 2 === 1) { d = d * 2; s += Math.floor(d / 10) + (d % 10); } else { s += d; }
    }
    var c = (10 - (s % 10)) % 10, ctl = v.charAt(8);
    ok = ctl === String(c) || ctl === 'JABCDEFGHI'.charAt(c);
  }
  if (!ok) { app.alert('El NIF/NIE/CIF "' + event.value + '" no es válido.'); event.rc = false; }
  else { event.value = v; }
}
"""

_JS_EMAIL = r"""
if (event.value !== '' && !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(event.value)) {
  app.alert('La dirección de correo electrónico no es válida.'); event.rc = false;
}
"""

_JS_TELEFONO = r"""
var v = event.value.replace(/[\s.\-()]/g, '');
if (v !== '') {
  if (!/^(\+|00)?[0-9]{9,15}$/.test(v)) { app.alert('El número de teléfono no es válido.'); event.rc = false; }
  else { event.value = v; }
}
"""

_JS_CP = r"""
if (event.value !== '' && !/^(0[1-9]|[1-4][0-9]|5[0-2])[0-9]{3}$/.test(event.value)) {
  app.alert('El código postal debe tener 5 dígitos y corresponder a una provincia española.');
  event.rc = false;
}
"""

_JS_IBAN = r"""
var v = event.value.toUpperCase().replace(/\s/g, '');
if (v !== '') {
  var ok = /^[A-Z]{2}[0-9]{2}[A-Z0-9]{10,30}$/.test(v) && (v.substr(0, 2) !== 'ES' || v.length === 24);
  if (ok) {
    var r = v.substr(4) + v.substr(0, 4), num = '';
    for (var i = 0; i < r.length; i++) {
      var ch = r.charAt(i);
      num += (ch >= 'A' && ch <= 'Z') ? String(ch.charCodeAt(0) - 55) : ch;
    }
    var resto = 0;
    for (var j = 0; j < num.length; j += 7) { resto = parseInt(String(resto) + num.substr(j, 7), 10) % 97; }
    ok = resto === 1;
  }
  if (!ok) { app.alert('El IBAN no es válido.'); event.rc = false; }
  else { event.value = v.replace(/(.{4})/g, '$1 ').replace(/\s$/, ''); }
}
"""


def acciones_js(tipo: str, decimales: int = 0) -> dict[str, str]:
    """Acciones adicionales (/AA) por tipo: K=pulsación, F=formato, V=validación."""
    if tipo == "fecha":
        return {"K": 'AFDate_KeystrokeEx("dd/mm/yyyy");',
                "F": 'AFDate_FormatEx("dd/mm/yyyy");'}
    if tipo == "importe":
        return {"K": 'AFNumber_Keystroke(2, 2, 0, 0, " €", false);',
                "F": 'AFNumber_Format(2, 2, 0, 0, " €", false);'}
    if tipo == "numero":
        return {"K": f'AFNumber_Keystroke({decimales}, 2, 0, 0, "", false);',
                "F": f'AFNumber_Format({decimales}, 2, 0, 0, "", false);'}
    js = {"nif": _JS_NIF, "email": _JS_EMAIL, "telefono": _JS_TELEFONO,
          "cp": _JS_CP, "iban": _JS_IBAN}.get(tipo)
    return {"V": js.strip()} if js else {}


# ---------------------------------------------------------------------------
# Equivalentes en Python
# ---------------------------------------------------------------------------

_LETRAS_DNI = "TRWAGMYFPDXBNJZSQVHLCKE"


def nif_valido(valor: str) -> bool:
    v = re.sub(r"[\s.\-]", "", valor or "").upper()
    if re.fullmatch(r"\d{8}[A-Z]", v):
        return _LETRAS_DNI[int(v[:8]) % 23] == v[8]
    if re.fullmatch(r"[XYZ]\d{7}[A-Z]", v):
        return _LETRAS_DNI[int(str("XYZ".index(v[0])) + v[1:8]) % 23] == v[8]
    if re.fullmatch(r"[ABCDEFGHJNPQRSUVW]\d{7}[0-9A-J]", v):
        s = 0
        for i, ch in enumerate(v[1:8], start=1):
            d = int(ch)
            if i % 2 == 1:
                d *= 2
                s += d // 10 + d % 10
            else:
                s += d
        c = (10 - s % 10) % 10
        return v[8] in (str(c), "JABCDEFGHI"[c])
    return False


def iban_valido(valor: str) -> bool:
    v = re.sub(r"\s", "", valor or "").upper()
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{10,30}", v):
        return False
    if v.startswith("ES") and len(v) != 24:
        return False
    r = v[4:] + v[:4]
    return int("".join(str(int(ch, 36)) for ch in r)) % 97 == 1


def email_valido(valor: str) -> bool:
    return bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]{2,}", valor or ""))


def cp_valido(valor: str) -> bool:
    return bool(re.fullmatch(r"(0[1-9]|[1-4]\d|5[0-2])\d{3}", valor or ""))


def telefono_valido(valor: str) -> bool:
    return bool(re.fullmatch(r"(\+|00)?\d{9,15}", re.sub(r"[\s.\-()]", "", valor or "")))


VALIDADORES_PY = {
    "nif": nif_valido,
    "iban": iban_valido,
    "email": email_valido,
    "cp": cp_valido,
    "telefono": telefono_valido,
}
