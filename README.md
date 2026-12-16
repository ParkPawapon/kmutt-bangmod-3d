# มจธ. บางมด ในรูปแบบ 3 มิติ

ผมแยกโมเดลนี้ออกมาจาก [Reunite](https://github.com/ParkPawapon/reunite) เผื่อใครอยากลองเก็บรายละเอียดตึกที่ตัวเองเรียนอยู่ จะได้เลือกตึกนั้นมาแก้ต่อได้เลย ผมใช้ข้อมูลแผนที่ของมหาวิทยาลัยเทคโนโลยีพระจอมเกล้าธนบุรีเพื่อการศึกษาเท่านั้นครับ

[ดาวน์โหลดทั้งชุด](https://github.com/ParkPawapon/kmutt-bangmod-3d/releases/latest/download/kmutt-bangmod-3d.zip) · [ดาวน์โหลดชุดข้อมูลและรูปอ้างอิง](https://github.com/ParkPawapon/kmutt-bangmod-3d/releases/latest/download/kmutt-bangmod-dataset.zip) · [ดูภาพอาคาร](previews/README.md) · [เครดิตภาพ](references/README.md)

![ภาพเรนเดอร์วิทยาเขตบางมดจากโมเดล เห็นอาคารเรียน สนามกีฬา และสระน้ำ](previews/bangmod-campus.webp)

ภาพเรนเดอร์จากโมเดลนี้ · ข้อมูลแผนที่ [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) และ [Overture Maps Foundation](https://docs.overturemaps.org/attribution/) รวมข้อมูลจาก Microsoft Global ML Building Footprints และ Google Open Buildings · [ที่มาและเงื่อนไข](NOTICE.txt)

## เริ่มจากไฟล์ไหนดี

| อยากทำอะไร | เปิดไฟล์นี้ |
| --- | --- |
| เลือกตึก แก้ผนัง ทำวัสดุ หรือจัดมุมถ่าย | [kmutt-bangmod.blend](models/kmutt-bangmod.blend) มีแสง วัสดุ และกล้อง 19 มุม |
| นำเข้าโปรแกรม 3D อื่น | [kmutt-bangmod-detail.glb](models/kmutt-bangmod-detail.glb) เก็บตำแหน่งจุดแบบ float32 |
| ใช้บนเว็บ | [kmutt-bangmod-web.glb](models/kmutt-bangmod-web.glb) ลดขนาดข้อมูลตำแหน่ง โดยเก็บจำนวนสามเหลี่ยมเท่าฉบับละเอียด |
| ดูเฉพาะมวลอาคารหรือทดลองจัดฉาก | [kmutt-bangmod.glb](models/kmutt-bangmod.glb) ประมาณ 196 KiB |
| ดูพิกัด ชื่ออาคาร และที่มาของความสูง | [GeoJSON](data/kmutt-bangmod.geojson) · [ตาราง CSV](data/kmutt-bangmod.csv) · [วิธีอ่านข้อมูล](data/README.md) |

### ลองแก้ตึก LX

1. เปิด `models/kmutt-bangmod.blend` ใน Blender 4.5 LTS แล้วพิมพ์ `N16` ในช่องค้นหาของ Outliner
2. เลือกตึก เลื่อนเมาส์กลับมาที่หน้าต่าง 3D แล้วกด `Numpad .` เพื่อซูมเข้าหา กด `Numpad /` เพื่อดูเฉพาะตึกนั้น ถ้าไม่มีแป้นตัวเลข ใช้เมนู **View → Frame Selected** และ **View → Local View → Toggle Local View**
3. ลองเทียบ [รูปจากลาน](https://commons.wikimedia.org/wiki/File:KMUTT_Bangmod_4.jpg) กับ [ภาพเรนเดอร์](previews/bangmod-lx-plaza.webp) ตรงเสาสีส้มกับแนวขอบพื้นโค้ง แล้วบันทึกเป็นไฟล์ใหม่

ใน Outliner กลุ่ม N มี 20 ชิ้น กลุ่ม S มี 19 ชิ้น ส่วนพื้น ต้นไม้ และสนามอยู่ในกลุ่ม Grounds ถ้าจะดูภาพจากกล้องหลักให้กด `Numpad 0`

ถ้าอยากให้สิ่งที่แก้ติดไปกับ GLB ทุกครั้งที่สร้างใหม่ ให้แก้ที่ [ข้อมูลต้นทางและโค้ดสร้างโมเดล](CONTRIBUTING.md) ด้วย การแก้ใน Blender จะอยู่ในไฟล์ที่บันทึกไว้

| ลานหน้า LX | ทางเข้าหอสมุด | หลังคา N12 และ N13 |
| --- | --- | --- |
| ![ลานหน้า LX](previews/bangmod-lx-plaza.webp) | ![ทางเข้าหอสมุด](previews/bangmod-n10.webp) | ![หลังคา N12 และ N13](previews/bangmod-n12-n13-roofs.webp) |

## ตรงไหนที่ยังอยากให้ช่วยกันดู

ผังบางมดมี 35 รหัสในชุดนี้ ตั้งแต่ N1 ถึง N20 และ S1 ถึง S15 ผมแยก S2 เป็นอาคารจอดรถกับอาคารสัมมนา และแยก S4 เป็นสี่ปีก จึงเลือกแก้ได้ **39 ชิ้น** ชุดนี้ทำเฉพาะภายนอกอาคารและพื้นที่รอบตึก

- **ฐานอาคาร N5, N6, N12 และ S8** ยังประมาณจากผังที่จัดแนวกับแผนที่เปิด
- **ความสูงทั้ง 39 ชิ้น** เป็นค่าประมาณ มี 15 ชิ้นที่ยังขาดข้อมูลจำนวนชั้น อีก 24 ชิ้นอ้างอิงจำนวนชั้นหรือชั้นสูงสุดที่พบในเอกสารและแผนที่
- **ด้านหลังตึกกับหลังคา** หลายจุดมีภาพให้ดูเพียงมุมเดียว ถ้ามีรูปที่ถ่ายเอง รบกวนบอกรหัสตึก วันที่ และทิศที่ถ่ายมาด้วยครับ จะช่วยได้มากเวลาเทียบกับ [รูปด้านทั้งห้ามุม](previews/README.md)

เก็บข้อมูลแผนที่เมื่อ 4 พฤศจิกายน 2569 และปรับรายละเอียดหลังคากับสนามกีฬาเมื่อ 19 พฤศจิกายน 2569 งานนี้ทำขึ้นเองเพื่อศึกษาอาคารใน มจธ. ระยะในไฟล์ยังไม่ผ่านการสำรวจภาคสนาม กรุณาอย่าใช้เป็นแบบก่อสร้างหรือแผนที่ทางการของมหาวิทยาลัย

## ถ้าจะนำไปใช้ต่อ

เอาไปศึกษา แก้ไข และแชร์งานที่ต่อยอดเพื่อการศึกษาได้ครับ ฝากใส่เครดิต [ParkPawapon / kmutt-bangmod-3d](https://github.com/ParkPawapon/kmutt-bangmod-3d) และเก็บ [ที่มาของข้อมูล](NOTICE.txt) ไปกับงานด้วย อ่าน [เงื่อนไขของแต่ละส่วน](LICENSE.md) ก่อนเผยแพร่ต่อ โดยเฉพาะภาพถ่ายที่มีเจ้าของแยกกัน

[วิธีสร้างโมเดลและส่งงานแก้ไข](CONTRIBUTING.md) · [บันทึกเทียบภาพรายอาคาร](references/EXTERIOR-REFERENCES.md) · [แจ้งจุดที่ควรแก้](https://github.com/ParkPawapon/kmutt-bangmod-3d/issues)
