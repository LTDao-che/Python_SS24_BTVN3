"""
        PHẦN 1: PHÂN TÍCH THIẾT KẾ HỆ THỐNG (CODE REVIEW & ARCHITECTURE)
1. Tại sao point_value_vnd lại là Class Attribute thay vì Instance Attribute?
   - Tính nhất quán toàn hệ thống: Tỷ giá quy đổi điểm (point_value_vnd) là thuộc tính dùng chung
     cho toàn bộ cửa hàng Rikkei Coffee. Tất cả các thẻ thành viên đều phải áp dụng cùng một tỷ giá.
   - Quản lý bộ nhớ & Dễ dàng bảo trì: Nếu khai báo trong __init__ (Instance Attribute), mỗi thẻ
     sẽ giữ riêng một giá trị tỷ giá. Khi cần cập nhật tỷ giá (Chức năng 5), hệ thống sẽ phải lặp
     qua tất cả các thẻ để sửa đổi thủ công, rất dễ gây bất đồng bộ dữ liệu và tốn tài nguyên bộ nhớ.
     Đặt làm Class Attribute cho phép ta chỉ cần cập nhật 1 lần duy nhất tại Class, lập tức áp dụng
     cho toàn bộ đối tượng hiện tại và tương lai.

2. Tại sao is_valid_card_id lại nên dùng @staticmethod? Có bắt buộc phải khởi tạo thẻ trước không?
   - Vai trò độc lập logic: Kiểm tra tính hợp lệ của mã thẻ là một hàm tiện ích (utility helper).
     Nó chỉ xử lý chuỗi đầu vào (string) và trả về True/False, hoàn toàn không phụ thuộc hay làm thay
     đổi trạng thái của một đối tượng thẻ cụ thể (không dùng self) hay biến lớp (không dùng cls).
   - Ngăn ngừa khởi tạo sai: Không cần và không nên khởi tạo một đối tượng thẻ trước khi kiểm tra.
     Sử dụng @staticmethod giúp hệ thống kiểm định mã thẻ "từ vòng gửi xe". Nếu mã hợp lệ mới tiến hành
     cấp phát vùng nhớ để tạo đối tượng MemberCard, tối ưu hóa hiệu năng và tránh rác dữ liệu.

3. Tính Đóng gói (Encapsulation) thông qua Name Mangling (__points) giải quyết bài toán bảo mật nào?
   - Chống gian lận điểm số: Trong thực tế, nếu để thuộc tính điểm ở dạng public (ví dụ: card.points = 1000),
     nhân viên thu ngân hoặc hacker có thể dễ dàng can thiệp và gán tùy tiện điểm số từ bên ngoài.
   - Ràng buộc quy trình nghiệp vụ: Đặt __points và __tier thành private (Name Mangling) khiến chúng
     không thể bị truy cập trực tiếp từ bên ngoài lớp dưới tên gốc. Điểm số chỉ có thể tăng lên thông qua
     giao dịch mua hàng thực tế (earn_points) hoặc giảm đi khi đổi ưu đãi hợp lệ (redeem_points). Việc
     không định nghĩa @points.setter đảm bảo dữ liệu điểm là "bất khả xâm phạm" ngoài luồng nghiệp vụ.
"""

import sys

class MemberCard:
    # Class Attribute - Tỷ giá quy đổi chung của toàn hệ thống (1 điểm = 1,000 VNĐ mặc định)
    point_value_vnd = 1000

    def __init__(self, card_id: str, name: str):
        self.card_id = card_id.strip().upper()
        self.name = name.strip().title()  
        self.__points = 0                  
        self.__tier = "Standard"           

    # --- GETTERS (Đọc dữ liệu Private) ---
    @property
    def points(self) -> int:
        """Getter lấy số điểm hiện tại. Không định nghĩa setter để bảo mật điểm số."""
        return self.__points

    @property
    def tier(self) -> str:
        """Getter lấy hạng thẻ hiện tại. Không định nghĩa setter để bảo mật hạng thẻ."""
        return self.__tier

    # --- STATIC METHOD (Kiểm tra định dạng thẻ) ---
    @staticmethod
    def is_valid_card_id(card_id: str) -> bool:
        """
        Kiểm tra mã thẻ hợp lệ:
        - Phải bắt đầu bằng 'RC' (Viết hoa bắt buộc).
        - Có độ dài đúng 4 ký tự.
        - 2 ký tự cuối phải là số (Ví dụ: RC01, RC99).
        """
        if len(card_id) != 4:
            return False
        if not card_id.startswith("RC"):
            return False
        if not card_id[2:].isdigit():
            return False
        return True

    # --- CLASS METHOD (Cập nhật tỷ giá hệ thống) ---
    @classmethod
    def update_point_value(cls, new_value: int) -> bool:
        """Cập nhật tỷ giá quy đổi điểm mới cho toàn bộ hệ thống."""
        if new_value <= 0:
            return False
        cls.point_value_vnd = new_value
        return True

    # --- INSTANCE METHODS (Các phương thức nghiệp vụ) ---
    def earn_points(self, bill_amount: int) -> tuple[int, bool]:
        """
        Tích điểm dựa trên tổng hóa đơn: 10,000 VNĐ = 1 điểm.
        Tự động nâng hạng lên VIP nếu tổng điểm tích lũy đạt từ 100 điểm trở lên.
        Trả về: (số điểm được cộng, True nếu được thăng hạng VIP / False nếu không)
        """
        if bill_amount <= 0:
            return 0, False

        points_earned = bill_amount // 10000
        self.__points += points_earned
        
        is_upgraded = False
        if self.__points >= 100 and self.__tier != "VIP":
            self.__tier = "VIP"
            is_upgraded = True
            
        return points_earned, is_upgraded

    def redeem_points(self, points_to_use: int) -> tuple[bool, int]:
        """
        Tiêu điểm để đổi ưu đãi giảm giá:
        - Kiểm tra tính hợp lệ của điểm muốn dùng.
        - Trừ điểm tương ứng và tính số tiền được giảm giá theo tỷ giá hiện tại.
        Trả về: (True nếu thành công, số tiền giảm giá) hoặc (False, 0 nếu thất bại)
        """
        if points_to_use <= 0 or points_to_use > self.__points:
            return False, 0
            
        self.__points -= points_to_use
        discount_amount = points_to_use * self.point_value_vnd
        return True, discount_amount

def get_integer_input(prompt: str, min_val: int = None) -> int:
    """Đảm bảo người dùng nhập đúng định dạng số nguyên hợp lệ."""
    while True:
        try:
            val = int(input(prompt).strip())
            if min_val is not None and val < min_val:
                print(f"Loi: Vui long nhap so lon hon hoac bang {min_val}!")
                continue
            return val
        except ValueError:
            print("Loi: Dinh dang nhap vao phai la so nguyen!")

def main():
    cards_database: list[MemberCard] = [
        MemberCard("RC01", "Nguyen Van A"),
        MemberCard("RC02", "Tran Thi B")
    ]
    
    cards_database[0].earn_points(1500000)  
    cards_database[1].earn_points(200000)   

    while True:
        print("\n" + "="*21 + " HE THONG THE THANH VIEN RIKKEI COFFEE " + "="*21)
        print("1. Xem danh sach the thanh vien")
        print("2. Dang ky the moi")
        print("3. Khach mua hang (Tich diem)")
        print("4. Khach dung diem (Doi uu dai)")
        print("5. Cap nhat ty gia quy doi diem (He thong)")
        print("6. Thoat chuong trinh")
        print("=" * 80)
        
        choice = input("Chon chuc nang (1-6): ").strip()

        if choice == '1':
            print("\n--- DANH SACH THE THANH VIEN ---")
            if not cards_database:
                print("He thong hien tai chua co the thanh vien nao.")
            else:
                for idx, card in enumerate(cards_database, 1):
                    # Đọc thông tin an toàn qua các Properties
                    print(f"{idx}. Ma: {card.card_id:<5} | Ten: {card.name:<20} | Diem: {card.points:<5} | Hang: {card.tier}")
            input("\nNhan Enter de quay lai menu chinh...")

        elif choice == '2':
            print("\n--- DANG KY THE THANH VIEN MOI ---")
            card_id = input("Nhap ma the (Vi du: RC03): ").strip()
            
            # Bẫy 2: Kiểm định định dạng mã thẻ qua Static Method trước khi tạo đối tượng
            if not MemberCard.is_valid_card_id(card_id):
                print("Loi: Ma the khong hop le!")
                print("Yeu cau: Ma the phai bat dau bang chu 'RC' (viet hoa) va tiep theo la dung 2 chu so (VD: RC01, RC99).")
                continue
                
            # Kiểm tra mã thẻ trùng lặp
            card_id_upper = card_id.upper()
            duplicate = any(card.card_id == card_id_upper for card in cards_database)
            if duplicate:
                print("\nLoi: Ma the da ton tai trong he thong!")
                print("Vui long kiem tra lai.")
                continue
                
            name = input("Nhap ten khach hang: ").strip()
            if not name:
                print("Loi: Ten khach hang khong duoc phep de trong!")
                continue
                
            # Khởi tạo đối tượng mới khi đã vượt qua tất cả các chốt chặn kiểm duyệt
            new_card = MemberCard(card_id, name)
            cards_database.append(new_card)
            
            print("\nDang ky the thanh vien thanh cong!")
            print(f"Ma the: {new_card.card_id}")
            print(f"Ten khach hang: {new_card.name}")
            print(f"Diem ban dau: {new_card.points}")
            print(f"Hang the: {new_card.tier}")
            input("\nNhan Enter de quay lai menu chinh...")

        elif choice == '3':
            print("\n--- KHACH MUA HANG - TICH DIEM ---")
            card_id = input("Nhap ma the: ").strip().upper()
            
            # Tìm kiếm đối tượng thẻ trong database
            found_card = next((card for card in cards_database if card.card_id == card_id), None)
            
            if not found_card:
                print("Loi: Khong tim thay ma the nay trong he thong!")
                continue
                
            bill_amount = get_integer_input("Nhap tong tien hoa don (VND): ", min_val=0)
            
            points_earned, is_upgraded = found_card.earn_points(bill_amount)
            
            print(f"\nKhach hang: {found_card.name}")
            print(f"Hoa don: {bill_amount:,} VND")
            print(f"So diem duoc tich: +{points_earned}")
            print(f"Tong diem hien tai: {found_card.points}")
            
            if is_upgraded:
                print("\nChuc mung! Khach hang da duoc nang hang len VIP.")
            print(f"Hang the hien tai: {found_card.tier}")
            input("\nNhan Enter de quay lai menu chinh...")

        elif choice == '4':
            print("\n--- KHACH DUNG DIEM - DOI UU DAI ---")
            print(f"Ty gia hien tai: 1 diem = {MemberCard.point_value_vnd:,} VND")
            
            card_id = input("Nhap ma the: ").strip().upper()
            found_card = next((card for card in cards_database if card.card_id == card_id), None)
            
            if not found_card:
                print("Loi: Khong tim thay ma the nay trong he thong!")
                continue
                
            points_to_use = get_integer_input("Nhap so diem muon su dung: ", min_val=1)
            
            success, discount = found_card.redeem_points(points_to_use)
            
            if success:
                print(f"\nDa tru {points_to_use} diem.")
                print(f"Khach hang duoc giam gia {discount:,} VND vao hoa don!")
                print(f"So diem con lai: {found_card.points}")
                print(f"Hang the hien tai: {found_card.tier}")
            else:
                print("\nLoi: Khong the doi diem!")
                print("So diem muon su dung vuot qua so diem hien co, hoac diem nhap khong hop le.")
                print(f"Diem hien tai cua khach: {found_card.points}")
                print("Diem cu duoc giu nguyen:")
                print(f"So diem sau giao dich: {found_card.points}")
                
            input("\nNhan Enter de quay lai menu chinh...")

        elif choice == '5':
            print("\n--- CAP NHAT TY GIA QUY DOI DIEM ---")
            print(f"Ty gia hien tai: 1 diem = {MemberCard.point_value_vnd:,} VND")
            
            new_rate = get_integer_input("Nhap ty gia moi cho 1 diem (VND): ", min_val=100)
            
            # Gọi Class Method cập nhật thuộc tính tĩnh của lớp
            if MemberCard.update_point_value(new_rate):
                print("\nCap nhat ty gia thanh cong!")
                print(f"Ty gia moi: 1 diem = {MemberCard.point_value_vnd:,} VND")
            else:
                print("Loi: Cap nhat ty gia that bai! Ty gia phai lon hon hoac bang 100 VND.")
                
            input("\nNhan Enter de quay lai menu chinh...")

        elif choice == '6':
            print("\nCam on ban da su dung he thong the thanh vien Rikkei Coffee!")
            print("Hen gap lai quy khach!")
            sys.exit(0)

        else:
            print("Loi: Lua chon khong hop le! Vui long chon so tu 1 do 6.")

main()