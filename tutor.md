# Tài liệu định hướng workspace Niwface

Tài liệu này tóm tắt cấu trúc workspace hiện tại, những phần đã hoạt động và một lộ trình để phát triển pipeline dữ liệu/máy học độc lập với ứng dụng iOS. Mục đích là giúp người tiếp quản hiểu rõ hiện trạng trước khi thêm dataset hay mô hình.

## 1. Cấu trúc tổng quan

```text
niwface/
├── .codex/
│   ├── hooks.json
│   └── skills/graphify/             # Hướng dẫn công cụ graphify của workspace
├── .github/workflows/ios.yml        # Workflow CI cho ứng dụng iOS
├── Assets.xcassets/                 # App icon và ảnh giao diện
├── Colors.xcassets/                 # Bộ màu giao diện
├── Face Analysis/
│   ├── AppDelegate.swift
│   ├── SceneDelegate.swift
│   ├── MMTHomeViewController.swift
│   ├── Data/
│   │   ├── CoreData.swift
│   │   └── Nerveous.xcdatamodeld/   # Mô hình dữ liệu Core Data
│   ├── Export/
│   │   ├── MMTExportManager.swift
│   │   └── MMTFacialNerveDataManagementSheetViewController.swift
│   ├── Face Overlay Content/
│   │   ├── BlendShapeCharacter.swift
│   │   └── VirtualContent.swift
│   ├── FacialNerveTest/
│   │   ├── MMTFacialNerveTestViewController.swift
│   │   └── MMTTexturedFace.swift
│   └── Utils/
│       ├── MMTRealtimeJSONClient.swift
│       ├── MMTSessionManager.swift
│       ├── MMTFacialExpression.swift
│       ├── MMTFacialNerveUtils.swift
│       ├── MMTEnums.swift
│       ├── MMTNavigationController.swift
│       ├── MMTButton.swift
│       ├── MMTRoundImage.swift
│       ├── SetupView.swift
│       ├── SetupViewModel.swift
│       └── tiện ích UIKit khác
├── Face Analysis.xcodeproj/         # Project, scheme và workspace Xcode
├── server/
│   ├── receiver.py                  # Receiver HTTP độc lập, không phải WebSocket app
│   └── websocket/
│       ├── app/main.py              # FastAPI WebSocket receiver
│       ├── config/server.yaml       # Cấu hình/mô tả receiver
│       ├── scripts/start.sh         # Khởi chạy Uvicorn trên cổng 8000
│       ├── requirements.txt
│       └── README.md
├── graphify-out/                    # Đồ thị mã nguồn, báo cáo và cache điều hướng
├── README.md
├── AGENTS.md
├── LICENSE
└── tutor.md                         # Tài liệu định hướng này
```

`Assets.xcassets` và `Colors.xcassets` chứa tài nguyên giao diện, không phải dữ liệu huấn luyện. `graphify-out/` là dữ liệu điều hướng/phân tích mã nguồn, không phải dataset sản phẩm. Các thư mục build, cache và môi trường Python nếu xuất hiện về sau cũng không nên được xem là nguồn dữ liệu huấn luyện.

## 2. Những gì workspace đã có

### Ứng dụng iOS và dữ liệu ARKit

- Đây là ứng dụng iOS Swift dùng ARKit/ARFaceTracking. Trong thời gian ghi, callback cập nhật khuôn mặt tạo các bản ghi chứa các hệ số blendshape, ví dụ chớp mắt, trạng thái lông mày và hàm; đồng thời ghi UUID, session ID, subject, biểu cảm và timestamp.
- Các bản ghi được lưu trong Core Data trên thiết bị. Khi kết thúc phiên, ứng dụng có thể xuất dữ liệu CSV vào thư mục Documents.
- Ứng dụng cũng dùng ARVideoKit để ghi/xuất media. Đây là nhánh riêng với stream dữ liệu blendshape; không nên giả định video được gửi kèm trong mỗi JSON.
- `MMTRealtimeJSONClient` sao chép các thuộc tính Core Data thành JSON, lưu hàng đợi bền vững ở Application Support và gửi từng bản ghi qua WebSocket khi đã cấu hình địa chỉ máy chủ. Nếu mất kết nối, hàng đợi còn lại được thử gửi lại.
- Màn hình Server nhận địa chỉ dạng `ws://<IP Ubuntu>:8000`. Endpoint app gọi là `/ws/arkit/<session UUID>`. Nút “Save & Test” kiểm tra kết nối bằng ping/pong, không phải gửi mẫu dữ liệu.

### Receiver hiện có

- `server/websocket/app/main.py` cung cấp FastAPI WebSocket receiver. Khi nhận một JSON hợp lệ, server thêm metadata nhận (thời gian UTC, session ID, nguồn `arkit`) và nối một dòng JSON vào `server/websocket/data/<session UUID>.jsonl`. UUID giúp bỏ qua bản ghi gửi lặp khi client thử lại sau khi mất ACK.
- `server/websocket/scripts/start.sh` cài requirements và chạy Uvicorn trên `0.0.0.0:8000`. README của receiver mô tả cách kết nối iPhone và lưu ý endpoint hiện không bật xác thực.
- `server/receiver.py` là một receiver HTTP khác, nhận POST ở `/recordings`, cổng mặc định 8080, cần `NIWFACE_TOKEN` và ghi mỗi record thành file JSON. Client iOS hiện không gọi endpoint HTTP này; không được nhầm nó với FastAPI WebSocket receiver.

### Chưa có trong workspace

Hiện chưa có pipeline ML, bộ dữ liệu gán nhãn, quy trình annotation, feature pipeline theo cửa sổ thời gian, baseline được đánh giá, model đã huấn luyện, hay inference service. Cũng chưa có định dạng chung hoàn chỉnh cho luồng camera thường; chưa thấy trong bản ghi ARKit hiện tại các cờ chất lượng/validity đầy đủ để phân biệt “không quan sát được” với giá trị đo bằng 0. Không được coi các mục này là đã triển khai chỉ vì được đề cập trong lộ trình bên dưới.

## 3. Lộ trình đề xuất cho dataset và học máy

1. **Chốt use case và quy ước nhãn.** Chọn một nhiệm vụ lao động cụ thể, vùng nhìn được phép, góc lắp đặt camera và khoảng thời gian cần đưa ra kết quả. Tách nhãn mệt mỏi/tỉnh táo khỏi nhãn tập trung. Chọn tham chiếu có thể thu thập đạo đức và lặp lại, chẳng hạn KSS định kỳ cùng annotation sự kiện.
2. **Định nghĩa data contract độc lập thiết bị.** Đặt một schema phiên bản hóa cho sample thô, session metadata, nguồn sensor, timestamp/clock, đơn vị và quality flags. ARKit và camera thường phải map về cùng abstraction nhưng vẫn giữ provenance. Không giả định schema receiver hiện tại đã đủ: hiện tại nó lưu payload nhận được và receiver có route ARKit cụ thể.
3. **Pilot có/không khẩu trang.** Thu dữ liệu từ cùng người trong cả hai điều kiện, nhiệm vụ và môi trường có kiểm soát. Lưu consent, mã người tham gia giả danh, điều kiện khẩu trang/kính, ánh sáng, chất lượng tracking, nhãn tham chiếu và thời điểm nhãn. Bảo vệ dữ liệu nhận dạng.
4. **Kiểm định tín hiệu vùng trên.** Định lượng tỷ lệ tracking hợp lệ, missingness và độ ổn định của mắt/mí mắt, lông mày, gaze/head pose trong từng điều kiện. Không suy diễn tín hiệu miệng bị che. Đánh giá cụ thể ảnh hưởng của kính bảo hộ, ánh sáng và góc mặt; nếu ARKit không giữ tracking đủ tốt thì điều chỉnh nguồn cảm biến trước khi học model.
5. **Tạo dataset có thể tái lập.** Giữ dữ liệu thô bất biến; tách rõ raw, curated, labels, features và split manifest. Ghi phiên bản schema, code và nguồn; kiểm tra UUID trùng, timestamp sai thứ tự, đơn vị, thiếu dữ liệu, lỗi phiên và mapping nhãn. Pseudonymize subject; không đưa tên subject/session hay thông tin nhãn vào feature.
6. **Xây baseline theo thời gian.** Tạo cửa sổ thời gian có quy tắc causal rõ ràng. Tính blink rate, eye closure/PERCLOS chỉ trên thời lượng quan sát hợp lệ, head nod/pose và gaze nếu đủ tin cậy; kèm tỷ lệ coverage và cờ chất lượng. Vẽ/đối chiếu đoạn có nhãn thủ công trước khi huấn luyện.
7. **Đánh giá đúng cách.** Chia train/validation/test theo người, không chia ngẫu nhiên các cửa sổ cùng người sang nhiều tập. Báo cáo riêng điều kiện có/không khẩu trang, độ nhạy/độ đặc hiệu, calibration, độ trễ, tỷ lệ abstain và khoảng tin cậy. Thử baseline luật đơn giản trước rồi model cây như XGBoost.
8. **Chỉ sau đó mới thử mô hình chuỗi.** Khi có đủ phiên dài và chuyển trạng thái, đánh giá mô hình chuỗi với cửa sổ causal, không rò rỉ tương lai. Giữ fatigue và inattention là hai đầu ra riêng. Mỗi đầu ra có thể là mức độ/xác suất cùng trạng thái “không đủ dữ liệu”; confidence thấp phải abstain thay vì ép thành nhãn.
9. **Demo sau đánh giá offline.** Có thể dựng inference/API riêng, nhưng không sửa app iOS đang được phát triển trên máy khác. Demo phải hiển thị trạng thái, độ tin cậy, lý do thiếu dữ liệu, phiên bản model và tình trạng sensor; không được tạo cảnh báo sức khỏe/lao động như kết luận chẩn đoán.

## 4. Prompt giao cho agent khác

Prompt dưới đây được viết để có thể sao chép nguyên khối cho một agent triển khai phần nền ML độc lập. Prompt có hơn 1.000 từ; yêu cầu agent kiểm tra workspace trước khi code và không sửa ứng dụng iOS.

```text
Bạn là agent kỹ thuật được giao xây dựng bộ xương sống (skeleton) cho pipeline dữ liệu và học máy của dự án Niwface. Hãy làm việc trực tiếp trong workspace hiện có, đọc cấu trúc và các file liên quan trước khi thay đổi. Mục tiêu của lượt này là tạo một nền tảng nhỏ, rõ ràng, kiểm thử được và độc lập với ứng dụng iOS; không phải huấn luyện một mô hình có hiệu năng tuyên bố được, không phải thu thập dữ liệu người thật, và không phải tích hợp inference vào app.

RÀNG BUỘC KHÔNG THƯƠNG LƯỢNG

1. Tuyệt đối không chỉnh sửa, di chuyển, xóa, đổi tên hoặc định dạng lại bất kỳ file nào trong “Face Analysis/”, “Face Analysis.xcodeproj/”, “Assets.xcassets/” hay “Colors.xcassets/”. Chủ dự án đang phát triển app ARKit trên một máy khác. Không thay đổi Swift, project settings, scheme, plist, Core Data model, UI, URL, WebSocket client hoặc payload phía iOS. Không tạo commit.
2. Giữ thay đổi trong một thư mục riêng cho ML, ưu tiên “ml/” ở root. Chỉ thêm file cần thiết cho skeleton, tests, fixtures tổng hợp và tài liệu ML trực tiếp liên quan. Không đưa dữ liệu cá nhân, video, khóa bí mật, token, ảnh mặt hoặc dataset thật vào git.
3. Không tự bịa dữ liệu, kết quả huấn luyện, độ chính xác, tính sẵn sàng sản xuất, hoặc kết luận y tế. Mọi ví dụ phải được ghi rõ là synthetic/demo. Nếu schema nguồn không có một trường thì đánh dấu không có/unknown, không dựng giá trị giả để làm pipeline chạy.
4. Trước khi làm, kiểm tra trạng thái git và giữ nguyên các thay đổi có sẵn của người dùng, kể cả file untracked. Không ghi đè file hiện hữu ngoài phạm vi được phép. Nếu cần một quyết định kiến trúc lớn hoặc có xung đột dữ liệu, dừng ở mức an toàn và báo rõ thay vì âm thầm mở rộng phạm vi.
5. Theo quy tắc của repository: nếu “graphify-out/graph.json” tồn tại, chạy “graphify query” trước lần grep/search/đọc source đầu tiên. Đọc hướng dẫn dự án thích hợp, tìm hiểu client/receiver/schema hiện có, rồi mới thiết kế adapter. Không để việc cập nhật graph hoặc lệnh build ghi vào source iOS.

BỐI CẢNH HIỆN TẠI

Niwface có ứng dụng iOS Swift dùng ARKit face tracking. Trong thời gian ghi, app tạo các bản ghi Core Data theo callback cập nhật khuôn mặt, chứa UUID, session ID, subject, timestamp, expression và nhiều hệ số ARKit blendshape. App xuất CSV trong Documents. Một client realtime lưu queue cục bộ rồi gửi từng record JSON qua WebSocket tới “/ws/arkit/<session UUID>” trên receiver FastAPI ở cổng 8000. Receiver hiện nối record đã nhận thành JSON Lines trong “server/websocket/data/<session UUID>.jsonl” và xác nhận bằng UUID. Có một chương trình HTTP khác ở “server/receiver.py”, dùng endpoint “/recordings” và token; đó là một nhánh khác, không mặc định là giao thức của app. Luồng dữ liệu realtime hiện không phải raw video. Đừng suy ra có tracking quality, gaze vector, head pose, sự kiện nhãn hay cờ visibility nếu chưa xác minh chúng tồn tại trong dữ liệu thực.

HƯỚNG SẢN PHẨM

Bài toán là nhận diện trạng thái người lao động khi đeo khẩu trang. Thành công là đánh giá được mệt mỏi/suy giảm tỉnh táo và thiếu tập trung trên người thật đang đeo khẩu trang bằng tín hiệu thực sự quan sát được từ mắt, mí mắt, lông mày/vùng trán, hướng nhìn và hướng/chuyển động đầu theo thời gian. Không lấy việc phát hiện khẩu trang làm thành công. Không dùng ngáp hay miệng làm tín hiệu bắt buộc. Mệt mỏi và thiếu tập trung là hai bài toán, hai đầu ra độc lập. Hệ thống phải biết từ chối dự đoán khi dữ liệu không đủ, đồng thời nêu lý do như tracking mất, mắt bị che, confidence thấp hoặc coverage không đủ.

NGUYÊN TẮC KHOA HỌC VÀ AN TOÀN

- Chỉ dùng phần được sensor quan sát. Không tái tạo, nội suy ngữ nghĩa, sinh ảnh hay đoán phần miệng bị khẩu trang che. Không xem mask là bằng chứng mệt mỏi. Kiểm tra domain shortcut và chênh lệch mask/no-mask.
- Missing, occluded, sensor-invalid và tracking-lost là các trạng thái riêng; không thay bằng số 0, không diễn giải mắt không thấy thành mắt nhắm. Giữ missingness mask/quality flags xuyên suốt ingest, feature và đánh giá. Nếu nguồn đầu vào hiện tại thiếu các cờ này, ghi rõ giới hạn và thiết kế schema để nhận chúng khi có.
- Không kết luận từ một frame, một lần chớp mắt, một lần nhìn lệch hoặc một lần cúi đầu. Dùng chuỗi thời gian và thời lượng hợp lệ. Không dùng cửa sổ tương lai nếu mục tiêu là cảnh báo trực tiếp.
- Dữ liệu khuôn mặt và trạng thái lao động nhạy cảm. Mặc định dùng mã participant giả danh, hạn chế truy cập, data minimization, consent rõ ràng, thời hạn lưu giữ, và tách khóa định danh khỏi dữ liệu phân tích. Không log payload cá nhân.
- Không coi model là công cụ chẩn đoán hoặc căn cứ kỷ luật người lao động. Đầu ra phải hỗ trợ đánh giá có người giám sát, thể hiện uncertainty và abstention.

PHẠM VI TRIỂN KHAI LẦN NÀY

Tạo cấu trúc Python gọn trong “ml/” có thể phát triển về sau. Đề xuất một layout hợp lý, chẳng hạn package nguồn, tests, configs mẫu không bí mật, thư mục data mẫu chỉ có README/.gitkeep nếu cần, và docs. Không thêm framework nặng hay dependency không cần thiết. Ưu tiên thư viện chuẩn; nếu thật sự cần dependency, khai báo rõ trong file manifest thuộc riêng “ml/”, pin hoặc giới hạn phiên bản có lý do, và đảm bảo môi trường chưa cài vẫn có hướng dẫn setup. Không dùng notebook làm nơi chứa logic cốt lõi.

Thiết kế các thành phần có ranh giới rõ:

1. Schema dữ liệu có version: định nghĩa session, record/time sample, sensor source, timestamp, identity pseudonym, mask condition, task context, measurements, validity/missingness, quality và label/reference. Không ép schema app phải thay đổi. Adapter đọc payload WebSocket JSONL hiện có và CSV export của app nếu có thể xác minh cột; giữ raw record/provenance, ánh xạ sang schema chuẩn ở lớp riêng. Các trường không có phải là optional/unknown, không bịa dữ liệu.
2. Ingest/validation: đọc đường dẫn do người dùng cung cấp, không hard-code đường dẫn dữ liệu cá nhân; báo lỗi có ngữ cảnh cho JSON hỏng, record sai kiểu, thiếu UUID, timestamp lỗi, phiên trộn lẫn, duplicate hoặc version không hỗ trợ. Không bỏ qua lỗi âm thầm. Chế độ validate không sửa raw file. Thêm giới hạn kích thước/đọc streaming hợp lý cho JSONL.
3. Dataset organization: mô tả raw, curated, labels, features, manifests và derived data. Không commit dataset thật. Có template manifest/schema và hướng dẫn nơi đặt dữ liệu an toàn. Ghi hash/version của nguồn, split manifest, preprocessing version và label provenance để tái lập.
4. Feature pipeline ban đầu: chỉ tạo khung và một vài hàm dễ kiểm tra cho time windows, quality coverage, blink/eye closure/PERCLOS hợp lệ khi đầu vào cho phép, eyebrow/head/gaze measurements nếu có. Mỗi feature cần đơn vị, yêu cầu đầu vào, missingness policy và phạm vi thời gian. Không tính PERCLOS từ vùng mắt không quan sát. Không gán nhãn tự động từ blendshape rồi dùng chính nó làm ground truth.
5. Đầu ra suy luận nền: định nghĩa một kiểu result có hai nhánh riêng fatigue/alertness và attention, confidence/uncertainty, status “prediction” hoặc “insufficient_data”, danh sách reason codes, cửa sổ thời gian, model version và data quality. Chưa cần mô hình thật; có thể cung cấp interface/protocol và mock được đánh dấu rõ. Không trả một nhãn chắc chắn khi thiếu tín hiệu.
6. Giao diện huấn luyện/đánh giá: tạo entry point hoặc API tối thiểu cho split-by-subject, baseline và metric report; nếu chưa có nhãn/dataset thì pipeline phải dừng với thông báo hướng dẫn rõ ràng thay vì tự tạo dataset. Bảo đảm mọi window của một participant chỉ nằm trong một split. Không dùng random row split. Có placeholder cho so sánh mask/no-mask và cảnh báo leakage.
7. Kiểm thử: fixture tổng hợp nhỏ, không có người thật, kiểm tra schema hợp lệ/không hợp lệ, missingness không biến thành zero, timestamp/window behavior, session isolation, subject-wise split và abstention khi coverage không đủ. Test không cần internet, server chạy hoặc dataset thật. Không kiểm tra bằng cách chỉ khẳng định một constant; kiểm tra hành vi quan sát được.
8. Tài liệu: hướng dẫn cài môi trường, validate sample, vị trí dữ liệu, schema, privacy, cách chạy test, lộ trình pilot và các giới hạn đã biết. Nêu rõ skeleton chưa có model đã huấn luyện và không thể tạo kết luận hiệu năng.

LỘ TRÌNH NGHIÊN CỨU CẦN ĐƯỢC GIỮ TRONG TÀI LIỆU

Không bắt đầu bằng lựa chọn deep network. Trước hết chốt kịch bản: nhiệm vụ, vùng nhìn được phép, vị trí camera/iPhone và câu hỏi cần trả lời. Sau đó pilot có và không khẩu trang trên cùng người/cùng nhiệm vụ, ghi timestamp và tham chiếu trạng thái như KSS theo quy trình được duyệt. Định lượng mắt, mí mắt, lông mày, đầu và gaze còn đo được ra sao khi có khẩu trang, kính bảo hộ hoặc ánh sáng yếu. Vẽ chuỗi theo thời gian và đối chiếu thủ công. Xây luật baseline rồi model cây như XGBoost; đánh giá chỉ dùng vùng trên và tách kết quả mask/no-mask. Chia theo người. Chỉ thử mô hình chuỗi khi đã có đủ phiên dài và chuyển trạng thái. Sau khi offline validation đạt tiêu chí, mới dựng demo realtime. Có thể giữ hai nguồn độc lập với thiết bị: ARKit và camera thường; map chúng vào schema chung nhưng không giả định chất lượng tương đương. Kiểm tra sớm việc ARKit có tracking ổn định với khẩu trang hay không.

Ba câu hỏi pilot bắt buộc phải được trả lời bằng dữ liệu, không bằng giả định:

1. Tín hiệu vùng trên nào còn đo đáng tin khi đeo khẩu trang?
2. Hiệu năng giảm bao nhiêu so với không đeo khẩu trang, trên participant chưa xuất hiện trong tập train?
3. Hệ thống có phát hiện được lúc nên trả “không đủ dữ liệu” hay không, và abstention ảnh hưởng thế nào tới coverage/risk?

ĐỊNH NGHĨA HOÀN THÀNH

Trước khi kết thúc, báo cáo cây file được thêm, mỗi module chịu trách nhiệm gì, schema/assumption nào đã xác minh và assumption nào chưa xác minh, lệnh cài đặt/test đã chạy, kết quả test thực tế, cùng các bước tiếp theo để pilot. Xác nhận rõ rằng không có file iOS/project/asset nào bị sửa. Nêu mọi hạn chế, thay vì tuyên bố đã có mô hình deep learning hoạt động nếu lượt này chỉ tạo skeleton. Giữ diff nhỏ, dễ đọc và có thể gỡ bỏ độc lập. Không thực hiện các thay đổi ngoài phạm vi chỉ để làm đẹp repository.
```
