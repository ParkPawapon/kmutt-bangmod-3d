# ข้อมูลที่ใช้ขึ้นโมเดลบางมด

เริ่มจาก [kmutt-bangmod.csv](kmutt-bangmod.csv) เพื่อหารหัสตึก แล้วใช้ `featureId` ค้นหารูปทรงใน [kmutt-bangmod.geojson](kmutt-bangmod.geojson) ตรงช่อง `features[].id` รหัสเดียวกันอยู่ใน `extras.featureId` ของโหนด GLB, Custom Properties ของวัตถุใน Blender และ [ทะเบียนภาพอ้างอิง](../references/tour.json)

ตัวอย่างเช่น S4 มีสี่ชิ้น ถ้าแก้เฉพาะปีกสูง 11 ชั้น ให้หา `S4-11-floors` การค้นด้วย `code = S4` จะเจอทั้งกลุ่ม

| ไฟล์ | ใช้ทำอะไร |
| --- | --- |
| [kmutt-bangmod.geojson](kmutt-bangmod.geojson) | ฐานอาคาร ขอบเขต พื้นที่สีเขียว น้ำและสนาม พร้อมแหล่งข้อมูลรายชิ้น แก้รูปทรงกับข้อมูลความสูงที่นี่ |
| [site-context.geojson](site-context.geojson) | แนวถนน ทางเดิน และต้นไม้ที่มีข้อมูล ใช้สร้างพื้นที่รอบอาคาร |
| [walking-network.json](walking-network.json) | ตำแหน่งจุดและแนวทางเดินจาก OpenStreetMap ใช้เว้นช่องให้บันได เสา และป้าย รวมถึงกำหนดแนวด้านหน้าของ N7 กับ S3 |
| [kmutt-bangmod.csv](kmutt-bangmod.csv) | ตารางสรุปเปิดในโปรแกรมตารางคำนวณได้ เข้ารหัส UTF-8 พร้อม BOM |
| [buildings.json](buildings.json) | ข้อมูลรายอาคารพร้อมแหล่งอ้างอิงแบบซ้อนชั้น เก็บรหัสฟีเจอร์ต้นทางและรุ่นข้อมูลเมื่อมี |
| [tour.json](../references/tour.json) | เลขกล้องกับลิงก์กลับไปยัง Virtual Tour ของมหาวิทยาลัย แยกตาม `featureId` |

CSV และ buildings.json สร้างจาก GeoJSON ถ้าแก้ไฟล์สองตัวนี้โดยตรง การสร้างโมเดลครั้งถัดไปจะเขียนทับ

## พิกัดและหน่วย

GeoJSON เก็บพิกัด WGS84 เป็น **ลองจิจูด แล้วตามด้วยละติจูด** จุดกำเนิดคือ `[100.49385, 13.65145]` แปลงเป็น UTM 47N (EPSG:32647) แล้วหักค่าพิกัดของจุดกำเนิดออก หน่วยเป็นเมตร ใน GLB แกน +X ไปตะวันออก +Y ขึ้น และ −Z ไปทางเหนือกริด ใน Blender หลังนำเข้า +X ไปตะวันออก +Y ไปทางเหนือกริด และ +Z ขึ้น ระดับพื้นเป็นศูนย์สมมติ

## อ่านความสูงอย่างไร

`heightM` คือความสูงที่ใช้ขึ้นรูป หน่วยเมตร `footprintAreaM2` เป็นพื้นที่ของฐานอาคารในแนวราบ หน่วยตารางเมตร ส่วน `footprintBasis`, `footprintSources` และ `footprintNote` บอกที่มาของเส้นรอบอาคารและส่วนที่ปรับจากต้นทาง

| ค่าใน heightBasis | จำนวนชิ้น | ความหมาย |
| --- | ---: | --- |
| published-levels | 7 | ใช้จำนวนชั้นที่เผยแพร่ |
| mapped-levels | 6 | ใช้จำนวนชั้นที่ระบุในข้อมูลแผนที่ |
| at-least-levels | 11 | พบหลักฐานว่าใช้งานถึงชั้นนี้ อาคารจริงอาจสูงกว่า |
| assumed | 15 | สมมติความสูงไว้ก่อน ยังขาดข้อมูลจำนวนชั้น |

เมื่อมีจำนวนชั้น ใช้ `floorCount × floorHeightM` ดูหลักฐานที่ `heightSource` เช่น LX ใช้ 15 ชั้น × 3.6 เมตร ได้ 54 เมตรในโมเดล ส่วนตัวเลข 70.75 เมตรใน [งานศึกษาหลังคา LX](https://directivepublications.org/journal-of-environmental-and-sciences/analysis-of-solar-power-generation-system-for-green-building-prototype-in-king-mongkuts-university-of-technology-thonburi) รวมชั้นใต้ดินกับดาดฟ้า จึงต้องระบุระดับอ้างอิงให้ตรงกันก่อนนำมาเทียบ

## ที่มา

ข้อมูลภูมิศาสตร์ [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright) และ [Overture Maps Foundation](https://docs.overturemaps.org/attribution/) รุ่น 2026-10-21.0 รวมฐานจาก [Microsoft](https://github.com/microsoft/GlobalMLBuildingFootprints) และ [Google Open Buildings](https://sites.research.google/gr/open-buildings/) นำมาคัดเลือก ตัดขอบ และจัดกลุ่ม แล้วตรวจรหัสกับ [ผัง มจธ.](https://bgm.kmutt.ac.th/MapNavi/MAPNAVI.html) ฐานข้อมูลอยู่ภายใต้ [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) ดูรายละเอียดใน [NOTICE.txt](../NOTICE.txt)
