# Ghost Editor cho Windows

Bộ mã này dựa trên [bản daff16f của kurbaitaev](https://github.com/kurbaitaev/ghost-editor/tree/daff16f62155f4d21877700dcc69c5b0bfb5a48f). Mã dự án dùng giấy phép MIT. Xem `ghost-editor/LICENSE` và `ghost-editor/docs/THIRD_PARTY/` cho các thành phần, phông và tư liệu đi kèm. Không dùng lại clip giới thiệu của tác giả trong video của bạn.

## Trên máy đã cài

Mở `Huong-dan.html`. Kéo video có lời nói vào `Ghost-Editor.cmd` hoặc nhấp đúp để chọn nhiều tệp. Trình chạy giữ nguyên bản gốc và tạo một thư mục có ngày giờ cho từng video dưới `%USERPROFILE%\Videos\Ghost-Editor`. Nó dừng ở bản xem trước. Xem hình và phụ đề trong `build\approval.html`. Sau khi sửa tệp nguồn của dự án, chạy `DUNG-LAI.cmd`. Khi đã duyệt, mở `XUAT-MP4.cmd`. Giữ cửa sổ chạy đến khi hoàn tất. Không đưa tệp giao diện HTML từ người lạ vào quy trình dựng.

Codex đọc hai kỹ năng ở hồ sơ người dùng. Thử yêu cầu “Dùng $ghost-editor dựng video ở D:\Video\quay.mp4 theo kiểu Caption News. Cắt khoảng lặng, giữ nguyên ý, dùng phụ đề tiếng Việt và cho xem trước. Không đăng bài.” Đối với Zernio chỉ có kỹ năng và kiểm tra bài đăng ngoại tuyến. Khi muốn đăng, kết nối theo [tài liệu Zernio](https://docs.zernio.com/mcp/setup) và duyệt đúng tài khoản, thời điểm, chú thích và video.

## Khôi phục trên Windows 10/11 x64 mới

1. Giải nén toàn bộ vào thư mục ngắn, ví dụ `D:\GhostSetup`. Máy hiện tại không cần cài lại. Bản ZIP là ảnh chụp mã đã chỉnh sửa, không có thư mục .git. Bản trên máy ban đầu có đầy đủ lịch sử Git.
2. Cài Codex, Git for Windows với Git Bash, Node.js 22 trở lên, Python 3.12 x64, uv, FFmpeg bản full và FFprobe. Với WinGet có thể dùng từng lệnh dưới đây cho thành phần còn thiếu, sau đó mở lại PowerShell.

```powershell
winget install --id Git.Git -e
winget install --id OpenJS.NodeJS.LTS -e
winget install --id Python.Python.3.12 -e
winget install --id astral-sh.uv -e
winget install --id Gyan.FFmpeg -e
```

3. Trong thư mục giải nén, kiểm tra `python -V` trả về 3.12 và chạy hai lệnh sau. Dùng `py -3.12` nếu máy có nhiều phiên bản.

```powershell
python -X utf8 .\Trien-khai.py --check
python -X utf8 .\Trien-khai.py --media
```

Lệnh đầu đối chiếu SHA-256 và công cụ. Lệnh thứ hai cài bản dựng cơ bản trong `%USERPROFILE%\.claude\skills\ghost-editor`, tạo liên kết thư mục, môi trường Python riêng trong `windows/runtime`, nạp HyperFrames, tải SFX và emoji. Có thể bỏ `--media` nếu chỉ cần phần dựng cơ bản. Lần đầu dùng Whisper sẽ tải mô hình. Mở phiên Codex mới. Nếu thư mục cài là bản khác, bộ cài dừng để giữ nguyên dữ liệu.

4. Trên máy khôi phục, mở PowerShell mới và thêm môi trường vào phiên trước khi tự gọi lệnh từ mã nguồn. Trình kéo thả tự làm việc này.

```powershell
$S = "$HOME\.claude\skills\ghost-editor"
$env:PYTHONUTF8 = "1"
if (Test-Path "$S\windows\runtime\Scripts\python.exe") {
  $env:Path = "$S\windows\runtime\Scripts;$env:Path"
}
$bash = "C:\Program Files\Git\bin\bash.exe"
Set-Location -LiteralPath $S
& $bash scripts/doctor.sh
```

## Thành phần nâng cao trên máy mới

Các lệnh sau dành cho máy mới nếu cần tách nền, phát hiện lời nói, màu phim hoặc đo chữ. Cần mạng, nhiều GB dung lượng và thời gian tải. Trên máy hiện tại các môi trường đã được tạo. Không tạo lại nếu thấy thư mục đã tồn tại. Tệp `versions` trong bộ ZIP lưu danh sách gói của từng môi trường theo lần cài thực tế. Bộ cài cơ bản chưa tự thêm các phần mở rộng.

```powershell
# Chạy trong cùng phiên đã đặt $S và $bash ở trên
uv python install 3.11 --no-bin
$env:PYTHON311 = (uv python find 3.11)
& $bash scripts/setup_captions.sh
& $bash scripts/setup_looks.sh
& $bash scripts/setup_audioqa.sh
uv venv -p $env:PYTHON311 "$HOME\.venvs\ghost-matte"
$M = "$HOME\.venvs\ghost-matte\Scripts\python.exe"
uv pip install --python $M -r scripts/matte-requirements.txt
& $M -c "import sys;sys.path.insert(0,'scripts');import matte,cutout_fx;matte.hf_dir('ZhengPeng7/BiRefNet-portrait');cutout_fx.weights_dir('lite')"
uv venv -p $env:PYTHON311 "$S\.venv-df"
uv pip install --python "$S\.venv-df\Scripts\python.exe" deepfilternet "torch<2.6" "torchaudio<2.6" soundfile "setuptools<81"
uv venv --system-site-packages -p 3.12 "$HOME\.venvs\ghost-media"
$env:MEDIA_PY = "$HOME\.venvs\ghost-media\Scripts\python.exe"
uv pip install --python $env:MEDIA_PY "mediapipe==1.1.0" "opencv-contrib-python==5.0.0.93" "numpy==2.4.6" "soundfile==0.12.1" pyloudnorm pillow google-genai
& $bash scripts/doctor.sh
```

Cho OCR, dùng Tesseract trong PATH hoặc thư mục Programs/Tesseract-OCR của người dùng. Thêm tệp vie, eng, rus từ [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast) vào thư mục tessdata. Whisper nhận dạng tiếng nói. Tesseract kiểm tra chữ đã xuất ra hình. Bản Windows dùng CPU cho một số mô hình. Nên giới hạn thời gian tách nền ở đoạn có hiệu ứng để giảm RAM và thời gian.

## Kiểm tra và cập nhật

- Xem `Bao-cao-kiem-tra.html` cho video mẫu. `doctor.txt` và `versions` ghi nhận máy đã cài, có thể khác trên máy mới. Thông báo thiếu khóa Gemini và tệp nhạc là trạng thái dự kiến của cấu hình dùng tiếng gốc. Tính năng xét người trong cảnh minh họa và đối chiếu bằng Gemini có thể không chạy hoặc không vượt kiểm tra nếu thiếu khóa. Giữ tệp .env và video riêng tư ngoài kho mã.
- Trên bản Git đã cài, dùng `git status`, `git fetch origin` và `git diff --stat HEAD..origin/main` trước khi chạy `git pull --ff-only`. Không ép ghi đè khi bản vá xung đột. Trên bản ZIP, tải phiên bản mới vào thư mục khác để so sánh. Với bản gốc đúng commit, có thể dùng `git apply --check` rồi `git apply` với đường dẫn đến Windows.patch. Trong thư mục ghost-editor của ZIP, bản vá đã có sẵn.
- Thay đổi cục bộ gồm nhận diện yêu cầu tiếng Việt, gọi Python từ Git Bash, khóa tệp Windows, OCR tiếng Việt, chuẩn hóa đường dẫn tài nguyên, dùng GSAP cục bộ khi có, giữ âm thanh gốc nếu không tìm thấy nhạc tự chọn và dùng số luồng x264 trong cấu hình. Trình kéo thả ở `ghost-editor/windows/ghost.py` là phần bổ sung. Không cập nhật mã gốc trên GitHub.
- Dữ liệu phát sinh, khóa, video cá nhân, bộ nhớ đệm mô hình, nhạc và gói SFX tải rời không được đóng lại trong ZIP. Ba bài kiểm thử gốc ở `tests` có thể chạy lần lượt bằng `python tests/test_assemble_sync.py`, `python tests/test_cutout_fx.py`, `python tests/test_decode_levels.py`.
