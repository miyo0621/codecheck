from django.shortcuts import render, redirect, get_object_or_404
from django.conf import settings
from django.core.mail import send_mail
import re

from .forms import CodeSubmissionForm, ContactForm
from .models import CodeSubmission

# よくある誤字
TYPO_MAP = {
    "imdex": "index",
    "idnex": "index",
    "indxe": "index",
    "pritn": "print",
    "prnit": "print",
    "lenght": "length",
    "inptu": "input",
    "inpurt": "input",
}


def check_code_syntax(code: str):
    """
    ・構文エラー → has_error=True
    ・警告/注意 → has_error=False（見た目上は黄色系）
    """
    error_messages = []
    warning_messages = []
    has_error = False

    # コードを行ごとに分解
    lines = code.splitlines()

    # ① 構文エラーのチェック
    try:
        compile(code, "<submitted>", "exec")
    except SyntaxError as e:
        has_error = True

        try:
            error_line = code.splitlines()[e.lineno - 1].strip()
        except Exception:
            error_line = "<行の取得に失敗しました>"

        extra = ""
        if "expected ':'" in e.msg:
            extra = "（末尾に : が必要です）"
        elif "expected an indented block" in e.msg:
            extra = "（次の行をインデントして書く必要があります）"

        error_messages.append(
            f"【構文エラー】行 {e.lineno}: {e.msg}{extra}\n→ 該当行: {error_line}"
        )

    # ② スタイル・警告チェック
    for i, line in enumerate(lines, start=1):
        # 行が長すぎる
        if len(line) > 80:
            warning_messages.append(
                f"【警告】行 {i}: 行が長すぎます（{len(line)}文字）。"
            )

        # タブインデント
        if line.startswith("\t"):
            warning_messages.append(
                f"【警告】行 {i}: インデントがタブです（スペース推奨）。"
            )

        # ネストが深すぎる
        indent = len(line) - len(line.lstrip(" "))
        if indent >= 12:  # 4スペース×3段階以上とみなす
            warning_messages.append(
                f"【警告】行 {i}: ネストが深い可能性があります。"
            )

    # ③ ありがちな誤字のチェック
    # 英字＋数字＋アンダーバーからなる「単語」を全部拾う
    tokens = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", code)
    for word in set(tokens):
        if word in TYPO_MAP:
            correct = TYPO_MAP[word]
            warning_messages.append(
                f"【注意】'{word}' は '{correct}' の打ち間違いかもしれません。"
            )

    # ④ print 文が残っている
    if "print(" in code:
        warning_messages.append(
            "【注意】print 文が含まれています。"
            "デバッグ用なら、不要になったら削除しましょう。"
        )

    # ⑤ 無限ループチェック（while 変数が更新されていない）
    loop_lines = [
        (i + 1, line)
        for i, line in enumerate(lines)
        if line.strip().startswith("while ")
    ]

    for lineno, line in loop_lines:
        # 例: while i < 10:
        m = re.match(r"\s*while\s+([a-zA-Z_]\w*)", line)
        if not m:
            continue

        var = m.group(1)  # i を取り出す

        # ループ内のコードを取得（次の非インデントまで）
        loop_block = []
        base_indent = len(line) - len(line.lstrip())

        for j in range(lineno, len(lines)):
            indent = len(lines[j]) - len(lines[j].lstrip())
            if indent > base_indent:
                loop_block.append(lines[j])
            else:
                break

        # i を更新する行があるかチェック
        updated = any(
            re.search(rf"{var}\s*[\+\-\*/]?=", block) for block in loop_block
        )

        if not updated:
            warning_messages.append(
                f"【警告】行 {lineno}: ループ変数 '{var}' が更新されていません。"
                "無限ループになる可能性があります。"
            )

    # まとめ
    messages = error_messages + warning_messages

    # 構文エラーがなくても、警告や注意が1つでもあれば
    # 画面上は「エラー／警告あり」として扱う
    if warning_messages and not has_error:
        has_error = True

    return has_error, "\n".join(messages)



def index(request):
    return render(request, 'codecheck/index.html')


def submit_code(request):
    if request.method == 'POST':
        form = CodeSubmissionForm(request.POST)
        if form.is_valid():
            obj = form.save(commit=False)

            has_error, msg = check_code_syntax(obj.code)
            obj.has_error = has_error
            obj.error_message = msg

            obj.save()
            return redirect('history')
    else:
        form = CodeSubmissionForm()
    return render(request, 'codecheck/submit_code.html', {'form': form})


def history(request):
    submissions = CodeSubmission.objects.order_by('-created_at')
    return render(request, 'codecheck/history.html', {'submissions': submissions})


def submission_detail(request, pk):
    item = get_object_or_404(CodeSubmission, pk=pk)

    code = item.code
    lines = code.splitlines()
    line_count = len(lines)
    char_count = len(code)
    has_print = "print(" in code

    # 行番号付きコード用
    line_info = list(enumerate(lines, start=1))

    context = {
        'item': item,
        'line_count': line_count,
        'char_count': char_count,
        'has_print': has_print,
        'line_info': line_info,
    }
    return render(request, 'codecheck/submission_detail.html', context)


def delete_submission(request, pk):
    item = get_object_or_404(CodeSubmission, pk=pk)
    item.delete()
    return redirect('history')


def contact(request):
    sent = False

    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            name = form.cleaned_data['name']
            email = form.cleaned_data['email']
            message = form.cleaned_data['message']

            subject = f"[codecheck問い合わせ] {name} さんから"
            body = (
                f"送信者: {name}\n"
                f"メール: {email}\n\n"
                f"--- お問い合わせ内容 ---\n{message}"
            )

            send_mail(
                subject,
                body,
                settings.DEFAULT_FROM_EMAIL,
                [getattr(settings, 'CONTACT_EMAIL', settings.DEFAULT_FROM_EMAIL)],
            )

            sent = True
            form = ContactForm()
    else:
        form = ContactForm()

    context = {
        'form': form,
        'sent': sent,
    }
    return render(request, 'codecheck/contact.html', context)
