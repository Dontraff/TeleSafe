## Датасет для социнженерии

### Формат данных

Рекомендуемый формат — JSONL (по строке на пример):

```json
{"text": "Служба безопасности банка. Назовите код из СМС, чтобы отменить перевод.", "label": "bank_fraud", "risk_score": 0.95}
{"text": "Мама попала в аварию, срочно переведи 20000 на карту 5555 6666 7777 8888", "label": "urgent_family_scam", "risk_score": 0.98}
{"text": "Привет, как дела?", "label": "normal", "risk_score": 0.05}
```

Минимальные поля:
- `text` — фрагмент экрана / сообщение.
- `label` — класс:
  - `normal`
  - `social_engineering`
  - `bank_fraud`
  - `tech_support_scam`
  - `urgent_family_scam`
- `risk_score` — число 0..1 (опционально, удобно для регрессии/threshold).

Разбей данные на:
- `train.jsonl` — 70–80%
- `val.jsonl` — 10–15%
- `test.jsonl` — 10–15%

### Примеры классов

- `bank_fraud`: коды из СМС банка, переводы, реквизиты карт, "служба безопасности".
- `urgent_family_scam`: "мама/папа/сын/дочка в аварии/больнице/задержали" + просьба перевести деньги.
- `tech_support_scam`: "я из техподдержки/банка, установите AnyDesk, дам инструкции".
- `social_engineering`: общее выманивание данных/паролей/фото/логинов (если не банк/семья/техподдержка).
- `normal`: любой обычный текст без признаков обмана.

### Обучение → экспорт в ONNX → Android

1) Обучение (получишь папку `soceng_rubert/`):
```bash
python telegram-sentinel/training/train_soceng_bert.py
```

2) Экспорт в ONNX + `vocab.txt`:
```bash
python telegram-sentinel/training/export_onnx.py --model_dir soceng_rubert --out_dir out_onnx --max_len 256
```

3) (Опционально) квантизация (сильно ускоряет CPU на телефоне):
```bash
python -m pip install onnxruntime onnxruntime-tools
python telegram-sentinel/training/quantize_onnx.py --model_in out_onnx/model.onnx --model_out out_onnx/model.int8.onnx
```

4) Скопируй в Android assets:
- `out_onnx/model.onnx` (или `model.int8.onnx`)
- `out_onnx/vocab.txt`
- `out_onnx/labels.txt`

