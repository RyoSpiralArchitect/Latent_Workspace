# V27 decision plan: fresh review, then operator response

Local, read-only reviewer, without parent conversation; project-local freeze
matched zero files and thaw removed the lock. No wider memory directories were
hidden. Source base: `773740e37e0b` plus the then-uncommitted decision draft,
audit and adapter. References below are to the **reviewed draft**, not current
line numbers. The reviewer did not run inference.

## Fresh reviewer output (Japanese; file pointers shortened)

1. **P1｜FT後に「binding が改善した」と判定できる測定がない。** 判定案の段階C（draft:78）は original だけ。FT後の1,536応答は、必要な証拠を読まない規則でも両 family とも128/128になる旧 primary だけを測る。したがって W が I に勝っても、近道が上手になった可能性は残る。**修正:** 旧 primary は厳密応答の副指標として残し、C とも訓練とも別の未使用グループを事前封印して、FT後の I/W を同一の読出し経路で比較する。追加予算がなければ、結論を「旧 bank のスコア改善」に限定する。
2. **P1｜証拠を片方ずつ隠す検査は、誰の証拠かを捨てる近道を排除しない。** intersections の公開 witness（audit.py:115）では、Quill には常に black、Vale には「全文中に red が4個なら red、そうでなく green が4個なら green、それ以外は blue」で **8/8**。誰の permit / pass にある色かは一度も見ない。**修正:** 新規組には「質問も全文の色別個数も同じだが、対象者への割当だけで正答が変わる」対を入れ、実際の入力上で検証する。これは公開例の反例で、将来の組やモデルがこの規則を使うという意味ではない。
3. **P1｜正しい書式の誤答だけでは、人物の取り違えと記憶を読めない失敗を分けられない。** FT準備の判断条件（draft:93）では、Workspace が記録を無視して常に `red`＋EOS を返しても、複数組で「きれいな選択誤り」が生じる。さらに旧 scorer（scoring.py:85）の `wrong_word_eos` は `unknown` まで含む。**修正:** 同じ記録・経路・回答語彙で単一事実を直接尋ねる対照を事前指定し、直接読出し成功を確認した組だけで、相手の現値・対象の旧値・その他の色・語彙外を別々に判定する。対照なしなら結論は「Workspace 経路の課題失敗」までで、binding 固有の障害とは呼ばない。

以上は設計と公開 fixture の読み取り監査。モデル応答・実行来歴・FT効果は未検証。

## Operator annotation after thaw

All three affect the decision and were accepted. [Revised decision and
budgets](../../../docs/v27/BINDING_CALIBRATION_DECISION.md):

- D would use unopened, separately sealed development identities at all
  six body/read combinations. Without D the old score cannot support a new
  claim about selecting the right evidence.
- [Replay](BALANCE.json) verifies the 8/8 shortcut and four counterpairs
  on which question + full word bag + the **specified** remaining evidence
  has a 3/4 ceiling (edited target ≤1/2). Projections differ; the pure
  one-field and compensated equal-bag edits are not interchangeable.
  These are exposed software examples, not the new C or D cohorts.
- [Supplementary tags](failure_tags.py) separate color errors from formatting,
  vocabulary-external words and uncertain old/other labels; they do not
  revise strict scores. The no-input constant-red control produces 32/128
  stable current-other matches on the historical primary. The new plan
  reports all rows and the direct-read-qualified subset. Even conditional
  errors are not proof of an internal binding mechanism.

Offline artifacts: [old bank and exposed cubes](AUDIT.json),
[A/B receipt adapter](receipt_contract.py). Replay from the repository root:

```sh
d=provenance/engineering/v27_binding_evidence_audit_20261204
python3 -B "$d/audit.py" | cmp - "$d/AUDIT.json"
python3 -B "$d/balance.py" | cmp - "$d/BALANCE.json"
python -m pytest -q tests/test_v27_binding_*.py
```
