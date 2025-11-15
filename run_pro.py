import time
import sys
import os
import hashlib
import subprocess
import configparser
import concurrent.futures # Thư viện chạy đa luồng
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.common.exceptions import TimeoutException

# --- CẤU HÌNH MẬT (Phải giống file Keygen) ---
SECRET_KEY = "Tool_MPLIS_Vip_Pro_2025_@!#" 
BASE_URL = "https://qtr.mplis.gov.vn/"

# ========================================================
# PHẦN 1: BẢO MẬT & CẤU HÌNH
# ========================================================

def lay_ma_may_windows():
    """Lấy UUID của Mainboard để làm mã máy (Chỉ chạy trên Windows)"""
    try:
        cmd = 'wmic csproduct get uuid'
        uuid = subprocess.check_output(cmd).decode().split('\n')[1].strip()
        return uuid
    except:
        return "UNKNOWN_MACHINE_ID"

def kiem_tra_ban_quyen():
    ma_may = lay_ma_may_windows()
    
    # Đường dẫn file license
    if getattr(sys, 'frozen', False):
        app_path = os.path.dirname(sys.executable)
    else:
        app_path = os.path.dirname(os.path.abspath(__file__))
    license_path = os.path.join(app_path, 'license.key')
    
    # Tính toán key chuẩn
    raw = f"{ma_may}|{SECRET_KEY}"
    key_chuan = hashlib.sha256(raw.encode()).hexdigest()[:16].upper()
    
    da_kich_hoat = False
    if os.path.exists(license_path):
        with open(license_path, 'r') as f:
            key_nhap = f.read().strip()
            if key_nhap == key_chuan:
                da_kich_hoat = True
                
    if not da_kich_hoat:
        print("\n" + "="*60)
        print("⛔️ MÁY TÍNH NÀY CHƯA ĐƯỢC CẤP PHÉP SỬ DỤNG!")
        print(f"👉 Mã Máy Của Bạn:  [{ma_may}]")
        print("\nVui lòng gửi Mã Máy này cho admin để mua bản quyền.")
        print("Sau khi có Key, hãy paste vào file 'license.key' cạnh file tool.")
        print("="*60)
        input("Ấn Enter để thoát...")
        sys.exit()
    else:
        print(f"✅ Bản quyền hợp lệ! (ID: {ma_may})")

def doc_cau_hinh():
    config = configparser.ConfigParser()
    try:
        # Đọc file config.txt (hỗ trợ tiếng Việt utf-8)
        if getattr(sys, 'frozen', False): path = os.path.dirname(sys.executable)
        else: path = os.path.dirname(os.path.abspath(__file__))
        
        config.read(os.path.join(path, 'config.txt'), encoding='utf-8')
        
        user = config['THONG_TIN']['taikhoan']
        pw = config['THONG_TIN']['matkhau']
        ds_ma = config['DANH_SACH_MA']['danh_sach']
        
        # Tách chuỗi thành list, xóa khoảng trắng thừa
        list_ma = [m.strip() for m in ds_ma.split(',') if m.strip()]
        
        return user, pw, list_ma
    except Exception as e:
        print(f"❌ Lỗi đọc file config.txt: {e}")
        print("Hãy đảm bảo file config.txt đúng định dạng mẫu.")
        input("Enter để thoát...")
        sys.exit()

# ========================================================
# PHẦN 2: HÀM XỬ LÝ CHO 1 TRÌNH DUYỆT (CORE LOGIC)
# ========================================================

def chay_mot_ma_ban_giao(ma_hien_tai, username, password, worker_id):
    """Hàm này sẽ chạy 1 trình duyệt riêng biệt cho 1 mã"""
    prefix = f"[Luồng {worker_id} - {ma_hien_tai[:6]}...]"
    print(f"{prefix} 🚀 Bắt đầu khởi động...")
    
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    # Tắt log rác
    options.add_experimental_option('excludeSwitches', ['enable-logging'])
    
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    wait = WebDriverWait(driver, 30) 
    actions = ActionChains(driver)

    # --- HÀM CON TRONG LUỒNG ---
    def cho_loading_xong(timeout=5):
        try: WebDriverWait(driver, timeout).until(EC.invisibility_of_element_located((By.CSS_SELECTOR, ".jquery-loading-modal__bg")))
        except: pass

    def check_popup_loi():
        try:
            btn = WebDriverWait(driver, 1).until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".jconfirm-buttons button.btn.btn-orange")))
            btn.click()
            print(f"{prefix} 🔨 Đã diệt popup lỗi.")
            time.sleep(1)
            return True
        except: return False
    
    def click_an_toan(element):
        try:
            check_popup_loi()
            element.click()
        except:
            check_popup_loi()
            driver.execute_script("arguments[0].click();", element)

    # --- BẮT ĐẦU LOGIC CHÍNH ---
    try:
        # 1. Đăng nhập
        driver.get(BASE_URL)
        try:
            wait.until(EC.visibility_of_element_located((By.NAME, "username"))).send_keys(username)
            driver.find_element(By.NAME, "password").send_keys(password)
            driver.find_element(By.CSS_SELECTOR, "button.login100-form-btn").click()
            WebDriverWait(driver, 60).until(EC.presence_of_element_located((By.CSS_SELECTOR, "a[to='TichHopDongBoDuLieu/QuanLyDotBanGiao']")))
        except: 
            WebDriverWait(driver, 300).until(EC.presence_of_element_located((By.CSS_SELECTOR, "a[to='TichHopDongBoDuLieu/QuanLyDotBanGiao']")))

        can_reset = True
        while True: # Vòng lặp xử lý mã này
            try:
                if can_reset:
                    check_popup_loi()
                    cho_loading_xong()
                    try:
                        driver.get(BASE_URL) # Reset về trang chủ để vào lại cho sạch
                        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "a[to='TichHopDongBoDuLieu/QuanLyDotBanGiao']"))).click()
                    except: pass

                    cho_loading_xong()
                    wait.until(EC.presence_of_element_located((By.ID, "tblTraCuuDotBanGiao")))
                    
                    # Tìm mã
                    rows = driver.find_elements(By.CSS_SELECTOR, "#tblTraCuuDotBanGiao tbody tr")
                    target = None
                    for r in rows:
                        if ma_hien_tai in r.text:
                            target = r
                            break
                    
                    if not target:
                        print(f"{prefix} ✅ Không thấy mã (hoặc đã xong). Kết thúc luồng.")
                        break # Hết mã thì tắt trình duyệt này
                    
                    click_an_toan(target)
                    cho_loading_xong()

                    # Vào chi tiết
                    try:
                        driver.find_element(By.ID, "drop1").click()
                        wait.until(EC.element_to_be_clickable((By.ID, "btnXemDanhSach"))).click()
                        cho_loading_xong()
                    except:
                        can_reset = True; continue
                    
                    can_reset = False

                # --- VÀO XỬ LÝ ---
                print(f"{prefix} 🔄 Đang vào xử lý hồ sơ...")
                check_popup_loi()
                
                try:
                    btn_xy_ly = wait.until(EC.element_to_be_clickable((By.ID, "btnXuLyDon")))
                    click_an_toan(btn_xy_ly)
                    
                    xpath_tree = "//a[contains(@class, 'jstree-anchor') and contains(., 'Thông tin đăng ký')]"
                    try:
                        WebDriverWait(driver, 10).until(EC.visibility_of_element_located((By.XPATH, xpath_tree)))
                    except:
                        if check_popup_loi():
                             can_reset = True; continue
                        else:
                            print(f"{prefix} ✅ Hết dữ liệu (Không mở được bảng). Kết thúc.")
                            try: 
                                driver.switch_to.alert.accept()
                            except: 
                                pass
                            break

                except Exception as e:
                    print(f"{prefix} ⚠️ Lỗi mở xử lý: {e}")
                    can_reset = True; continue

                # --- LOOP NEXT ---
                count = 0
                het_danh_sach = False
                while True:
                    try:
                        cho_loading_xong()
                        check_popup_loi()
                        
                        wait.until(EC.visibility_of_element_located((By.XPATH, xpath_tree)))
                        all_nodes = driver.find_elements(By.XPATH, xpath_tree)
                        
                        # NODE TRÁI
                        node_trai = all_nodes[0]
                        if len(node_trai.find_elements(By.CSS_SELECTOR, "span.badge-success")) > 0:
                            pass # Đã làm rồi
                        else:
                            actions.context_click(node_trai).perform()
                            try:
                                menu = WebDriverWait(driver, 2).until(EC.element_to_be_clickable((By.XPATH, "//a[contains(., 'Thêm vào dữ liệu vận hành')]")))
                                menu.click()
                                cho_loading_xong(timeout=10)
                            except:
                                actions.move_by_offset(10, 10).click().perform()

                        # NODE PHẢI
                        check_popup_loi()
                        all_nodes_new = driver.find_elements(By.XPATH, xpath_tree)
                        node_phai = all_nodes_new[-1]
                        actions.context_click(node_phai).perform()
                        wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "a[rel='4']"))).click()

                        count += 1
                        print(f"{prefix}      -> Xong hồ sơ {count}")

                        # NEXT
                        check_popup_loi()
                        btn_next = driver.find_element(By.ID, "btnStepForward")
                        if "disabled" in btn_next.get_attribute("class"):
                            het_danh_sach = True
                            break
                        click_an_toan(btn_next)

                    except Exception as e:
                        if check_popup_loi(): continue
                        print(f"{prefix} ⚠️ Lỗi hồ sơ, thử next: {e}")
                        try: 
                            btn_next = driver.find_element(By.ID, "btnStepForward")
                            click_an_toan(btn_next)
                        except: 
                            can_reset = True; break

                # --- ĐỒNG BỘ ---
                if can_reset: continue
                
                print(f"{prefix} 💾 Đang đồng bộ...")
                try:
                    driver.find_element(By.XPATH, "//a[contains(@class, 'btn') and contains(., 'Đóng')]").click()
                    cho_loading_xong()
                    
                    if het_danh_sach:
                        sync = driver.find_element(By.ID, "btnDongBoDonDaDuyet")
                        driver.execute_script("arguments[0].scrollIntoView(true);", sync)
                        click_an_toan(sync)
                        
                        check_popup_loi() # Nếu nó là lỗi
                        try: 
                            WebDriverWait(driver, 3).until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button.btn.btn-orange"))).click()
                        except: pass

                        print(f"{prefix} ⏳ Chờ đồng bộ 65s...")
                        cho_loading_xong(timeout=120)
                        time.sleep(65)
                except Exception as e:
                    print(f"{prefix} ⚠️ Lỗi đồng bộ: {e}")

            except Exception as e:
                print(f"{prefix} ❌ Lỗi lớn, thử lại: {e}")
                can_reset = True
                time.sleep(5)

    except Exception as e:
        print(f"{prefix} ❌ Crash: {e}")
    finally:
        driver.quit()
        print(f"{prefix} 🏁 ĐÃ KẾT THÚC.")

# ========================================================
# PHẦN 3: MAIN CONTROLLER (QUẢN LÝ ĐA LUỒNG)
# ========================================================

def main():
    # 1. Kiểm tra bản quyền
    kiem_tra_ban_quyen()
    
    # 2. Đọc thông tin khách hàng
    user_name, pass_word, list_ma_dot = doc_cau_hinh()
    
    if not list_ma_dot:
        print("⚠️ Không có mã nào trong file config.txt")
        return

    print(f"🔥 ĐANG KHỞI CHẠY {len(list_ma_dot)} LUỒNG XỬ LÝ ĐỒNG THỜI...")
    
    # 3. Chạy song song (Multi-threading)
    # max_workers=3 nghĩa là tối đa 3 trình duyệt chạy cùng lúc (để đỡ lag máy)
    # Nếu khách điền 5 mã, nó chạy 3 cái trước, xong cái nào thì chạy tiếp cái thứ 4.
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        futures = []
        for i, ma in enumerate(list_ma_dot):
            # Gửi task vào pool
            futures.append(executor.submit(chay_mot_ma_ban_giao, ma, user_name, pass_word, i+1))
        
        # Chờ tất cả hoàn thành
        for future in concurrent.futures.as_completed(futures):
            try:
                future.result()
            except Exception as e:
                print(f"❌ Có luồng bị lỗi: {e}")

    print("\n🎉🎉🎉 TẤT CẢ CÁC LUỒNG ĐÃ HOÀN THÀNH!")
    input("Ấn Enter để thoát...")

if __name__ == "__main__":
    main()