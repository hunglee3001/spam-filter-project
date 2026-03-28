// ============================================================
// CẤU HÌNH — chỉ cần sửa dòng này nếu backend chạy cổng khác
// ============================================================
const API_BASE = 'http://localhost:8000/api';

// Biến toàn cục
let bieuDo       = null;   // Giữ tham chiếu biểu đồ để hủy trước khi vẽ lại
let emailIdHien  = null;   // ID của email vừa dự đoán (dùng cho feedback)

// ============================================================
// KHỞI ĐỘNG — chạy ngay khi trang load xong
// ============================================================
document.addEventListener('DOMContentLoaded', () => {
    kiemTraServer();
    taiLichSu();
    taiThongKe();
    capNhatFooterTime();
});

// ============================================================
// TÍNH NĂNG: KIỂM TRA SERVER CÒN SỐNG KHÔNG
// Dùng cho ngày 7 — monitoring
// ============================================================
async function kiemTraServer() {
    const dot  = document.querySelector('.dot-status');
    const text = document.getElementById('statusText');
    try {
        const res = await fetch(`${API_BASE}/health`, { signal: AbortSignal.timeout(3000) });
        if (res.ok) {
            dot.classList.add('online');
            text.innerText = 'Đã kết nối';
        } else throw new Error();
    } catch {
        dot.classList.add('offline');
        text.innerText = 'Mất kết nối';
    }
}

// ============================================================
// TÍNH NĂNG 1: ĐỌC FILE KHI TẢI LÊN
// Giữ nguyên logic cũ của bạn, thêm hiển thị tên file
// ============================================================
document.getElementById('fileUpload').addEventListener('change', function (event) {
    const file = event.target.files[0];
    if (!file) return;

    // Hiển thị tên file đã chọn
    document.getElementById('tenFile').innerText = `↑ Đã chọn: ${file.name}`;

    const reader = new FileReader();
    reader.onload = function (e) {
        document.getElementById('emailInput').value = e.target.result;
    };
    reader.readAsText(file, 'UTF-8');
});

// ============================================================
// TÍNH NĂNG 2: BẤM NÚT KIỂM TRA — GỌI API THẬT
// Đây là thay đổi quan trọng nhất so với code cũ:
// setTimeout giả lập → fetch() gọi FastAPI thật
// ============================================================
document.getElementById('btnKiemTra').addEventListener('click', async function () {
    const noiDungEmail = document.getElementById('emailInput').value;

    // Validate đầu vào
    if (noiDungEmail.trim() === '') {
        runShake('emailInput');
        return;
    }

    const btn = document.getElementById('btnKiemTra');

    // Disable nút, tránh spam click
    btn.disabled  = true;
    btn.innerText = 'Đang phân tích...';

    // Ẩn kết quả cũ
    document.getElementById('nhanKetQua').innerText   = '—';
    document.getElementById('nhanKetQua').className   = 'nhan-ket-qua';
    document.getElementById('moTaKetQua').innerText   = '';
    document.getElementById('feedbackWrap').style.display = 'none';
    document.getElementById('camOn').classList.add('hidden');

    try {
        // ── GỌI FASTAPI ──────────────────────────────────────
        const response = await fetch(`${API_BASE}/predict`, {
            method:  'POST',
            headers: { 'Content-Type': 'application/json' },
            body:    JSON.stringify({ text: noiDungEmail })
        });

        if (!response.ok) {
            const err = await response.json().catch(() => ({}));
            throw new Error(err.detail || `Lỗi server: ${response.status}`);
        }

        const data = await response.json();
        // data từ FastAPI: { label, probability, confidence, keywords, message }
        // Lưu ID để dùng cho feedback (nếu backend trả id)
        emailIdHien = data.id ?? null;

        // Map sang format hienThiKetQua()
        const mapped = {
            label:     data.label === 'spam' ? 'SPAM' : 'HAM',
            spam_prob: Math.round(data.probability * 100),
            ham_prob:  Math.round((1 - data.probability) * 100),
            do_tin_cay: data.confidence ?? '',
            mo_ta:     data.message     ?? '',
            keywords:  (data.keywords ?? []).map(k => ({ word: k, prob: '' }))
        };

        hienThiKetQua(mapped);

        // Tự động làm mới lịch sử và thống kê sau khi có kết quả
        taiLichSu();
        taiThongKe();

    } catch (err) {
        // Hiển thị lỗi rõ ràng, không để trang đứng im
        const nhan = document.getElementById('nhanKetQua');
        nhan.innerText = '⚠ ' + err.message;
        nhan.className = 'nhan-ket-qua';
        document.getElementById('khu-vuc-ket-qua').classList.remove('hidden');
        console.error('Lỗi chi tiết:', err);
    } finally {
        // Luôn bật lại nút dù thành công hay lỗi
        btn.disabled  = false;
        btn.innerText = 'Phân tích →';
    }
});

// ============================================================
// TÍNH NĂNG 3: HIỂN THỊ KẾT QUẢ
// ============================================================
function hienThiKetQua(data) {
    const isSpam = data.label === 'SPAM';

    // Hiện section kết quả
    document.getElementById('khu-vuc-ket-qua').classList.remove('hidden');
    document.getElementById('khu-vuc-chi-tiet').classList.remove('hidden');

    // Nhãn chính
    const nhan = document.getElementById('nhanKetQua');
    nhan.innerText = isSpam
        ? `SPAM — ${data.spam_prob}%`
        : `AN TOÀN — ${data.ham_prob}%`;
    nhan.className = isSpam ? 'nhan-ket-qua spam' : 'nhan-ket-qua ham';

    // Mô tả
    const moTa = data.mo_ta || (isSpam
        ? `Độ tin cậy: ${data.do_tin_cay}. Email này có dấu hiệu spam rõ ràng.`
        : `Độ tin cậy: ${data.do_tin_cay}. Email này trông an toàn.`);
    document.getElementById('moTaKetQua').innerText = moTa;

    // Thanh xác suất
    document.getElementById('labelPhanTram').innerText =
        `Spam: ${data.spam_prob}%`;
    const fill = document.getElementById('thanhFill');
    fill.style.width = `${data.spam_prob}%`;
    fill.className   = isSpam ? 'thanh-fill spam' : 'thanh-fill ham';

    // Biểu đồ tròn
    veBieuDo(data.spam_prob, data.ham_prob);

    // Bảng từ khóa
    capNhatBangTuKhoa(data.keywords);

    // Hiện khu vực feedback
    document.getElementById('feedbackWrap').style.display = 'block';

    // Cuộn xuống kết quả
    document.getElementById('khu-vuc-ket-qua')
        .scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// ============================================================
// TÍNH NĂNG 4: VẼ BIỂU ĐỒ TRÒN
// ============================================================
function veBieuDo(spamProb, hamProb) {
    const ctx = document.getElementById('bieuDoXacSuat').getContext('2d');
    if (bieuDo !== null) bieuDo.destroy();

    bieuDo = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Spam', 'An toàn'],
            datasets: [{
                data:            [spamProb, hamProb],
                backgroundColor: ['#f04e4e', '#3dd68c'],
                borderColor:     ['#2a1a1a', '#0f2a1e'],
                borderWidth:     3,
                hoverOffset:     4
            }]
        },
        options: {
            responsive:  true,
            cutout:      '68%',
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        color:     '#8b92a8',
                        font:      { family: 'IBM Plex Mono', size: 11 },
                        boxWidth:  10,
                        padding:   14
                    }
                },
                tooltip: {
                    callbacks: {
                        label: ctx => ` ${ctx.label}: ${ctx.raw}%`
                    }
                }
            }
        }
    });
}

// ============================================================
// TÍNH NĂNG 5: CẬP NHẬT BẢNG TỪ KHÓA
// ============================================================
function capNhatBangTuKhoa(danhSachTu) {
    const tbody = document.querySelector('#bangTuKhoa tbody');
    tbody.innerHTML = '';

    if (!danhSachTu || danhSachTu.length === 0) {
        tbody.innerHTML = '<tr><td colspan="3" class="chua-co">Không tìm thấy từ khóa đáng ngờ</td></tr>';
        return;
    }

    danhSachTu.forEach((item, index) => {
        // Quyết định màu mức độ dựa trên vị trí (top 1-2 = đỏ, 3-4 = cam, còn lại = xanh)
        let badgeClass = 'badge-ham';
        let mucDo = item.prob || 'Thấp';
        if (index < 2) { badgeClass = 'badge-spam'; mucDo = item.prob || 'Cao';    }
        else if (index < 4) { badgeClass = 'badge-mid'; mucDo = item.prob || 'Trung bình'; }

        tbody.innerHTML += `
            <tr>
                <td>${index + 1}</td>
                <td>${item.word}</td>
                <td class="${badgeClass}">${mucDo}</td>
            </tr>`;
    });
}

// ============================================================
// TÍNH NĂNG 6: GỬI FEEDBACK — dùng cho ngày 6 retrain
// Khi user bấm "Sai — đây là Spam/Ham", gọi API /feedback
// ============================================================
async function guiFeedback(loai) {
    const camOn = document.getElementById('camOn');
    const btns  = document.querySelectorAll('.btn-feedback');
    btns.forEach(b => b.disabled = true);

    // Nếu không có id (mock data) thì chỉ hiện thông báo
    if (!emailIdHien) {
        camOn.innerText = 'Cảm ơn phản hồi! (Sẽ lưu khi kết nối backend)';
        camOn.classList.remove('hidden');
        return;
    }

    try {
        await fetch(`${API_BASE}/feedback`, {
            method:  'POST',
            headers: { 'Content-Type': 'application/json' },
            body:    JSON.stringify({
                email_id:      emailIdHien,
                correct_label: loai === 'correct'
                    ? document.getElementById('nhanKetQua').className.includes('spam') ? 'spam' : 'ham'
                    : loai
            })
        });
        camOn.innerText = 'Đã ghi nhận, cảm ơn bạn!';
    } catch {
        camOn.innerText = 'Gửi phản hồi thất bại, thử lại sau.';
    } finally {
        camOn.classList.remove('hidden');
    }
}

// ============================================================
// TÍNH NĂNG 7: TẢI LỊCH SỬ TỪ BACKEND
// Gọi GET /api/history, hiển thị 20 email gần nhất
// ============================================================
async function taiLichSu() {
    const wrap = document.getElementById('danhSachLichSu');
    try {
        const res = await fetch(`${API_BASE}/history`);
        if (!res.ok) throw new Error();
        const logs = await res.json();

        if (!logs.length) {
            wrap.innerHTML = '<p class="chua-co-ls">Chưa có lịch sử. Hãy kiểm tra một email!</p>';
            return;
        }

        wrap.innerHTML = logs.map(log => {
            const isSpam  = log.label === 'spam';
            const thoiGian = formatTime(log.created_at);
            return `
            <div class="lich-su-item">
                <span class="ls-preview">${log.text_preview || '(không có nội dung)'}</span>
                <div class="ls-meta">
                    <span class="ls-label ${isSpam ? 'spam' : 'ham'}">
                        ${isSpam ? 'SPAM' : 'HAM'}
                    </span>
                    <span class="ls-prob">${Math.round(log.probability * 100)}%</span>
                    <span class="ls-time">${thoiGian}</span>
                </div>
            </div>`;
        }).join('');

    } catch {
        wrap.innerHTML = '<p class="chua-co-ls">Không tải được lịch sử — backend chưa kết nối.</p>';
    }
}

// ============================================================
// TÍNH NĂNG 8: TẢI THỐNG KÊ TỪ BACKEND
// Gọi GET /api/stats, hiển thị tổng số email, tỉ lệ spam
// ============================================================
async function taiThongKe() {
    try {
        const res = await fetch(`${API_BASE}/stats`);
        if (!res.ok) throw new Error();
        const stats = await res.json();

        document.getElementById('tkTong').innerText  = stats.total       ?? '—';
        document.getElementById('tkSpam').innerText  = stats.spam_count  ?? '—';
        document.getElementById('tkHam').innerText   = stats.ham_count   ?? '—';
        document.getElementById('tkTyLe').innerText  =
            stats.total > 0
                ? `${Math.round(stats.spam_ratio * 100)}%`
                : '—';
    } catch {
        // Backend chưa chạy — giữ nguyên "—"
    }
}

// ============================================================
// TIỆN ÍCH
// ============================================================

// Hiệu ứng rung nhẹ khi validate thất bại
function runShake(id) {
    const el = document.getElementById(id);
    el.style.transition = 'border-color .1s';
    el.style.borderColor = 'var(--spam)';
    setTimeout(() => { el.style.borderColor = ''; }, 800);
    el.focus();
}

// Format thời gian "x phút trước"
function formatTime(isoStr) {
    if (!isoStr) return '';
    const diff = Math.floor((Date.now() - new Date(isoStr)) / 1000);
    if (diff < 60)   return `${diff}s trước`;
    if (diff < 3600) return `${Math.floor(diff/60)}p trước`;
    if (diff < 86400) return `${Math.floor(diff/3600)}h trước`;
    return new Date(isoStr).toLocaleDateString('vi-VN');
}

// Cập nhật giờ ở footer
function capNhatFooterTime() {
    const el = document.getElementById('footerTime');
    const update = () => {
        el.innerText = new Date().toLocaleTimeString('vi-VN');
    };
    update();
    setInterval(update, 1000);
}
