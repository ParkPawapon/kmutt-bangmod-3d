# ช่วยปรับตึกให้เหมือนขึ้น

ถ้าเห็นจุดที่ควรแก้ เปิด [Issue](https://github.com/ParkPawapon/kmutt-bangmod-3d/issues) พร้อมรหัสอาคาร ด้านที่เห็น วันที่ถ่าย และจุดที่ต่างจากโมเดลได้เลยครับ ถ้ามีระยะที่วัดจริง ช่วยบอกหน่วยและวัดจากไหนถึงไหนด้วย เช่น จากพื้นหน้าประตูถึงใต้ท้องกันสาด

ถ้าแนบรูป รบกวนใช้รูปที่มีสิทธิ์เผยแพร่ ระบุชื่อผู้ถ่าย ที่มา และเงื่อนไข ถ้ายังไม่แน่ใจ ให้ส่งลิงก์ต้นทางแทนไฟล์ภาพ หลีกเลี่ยงรูปที่เห็นใบหน้า ป้ายทะเบียน หรือข้อมูลส่วนตัวชัดเจน

## แก้ตรงไหน

| ส่วนที่แก้ | ไฟล์ |
| --- | --- |
| ฐานอาคาร ความสูง ชื่อ และที่มา | [kmutt-bangmod.geojson](data/kmutt-bangmod.geojson) และ [วิธีอ่านฟิลด์](data/README.md) |
| มวลอาคารต่างระดับ N7 และ S3 | [massing.py](src/massing.py) |
| ผนัง ช่องเปิด กระจก ระแนง | [facades.py](src/facades.py) · [wall.py](src/wall.py) · [observed_elevations.py](src/observed_elevations.py) |
| ทางเข้า ป้าย และโครงประกอบ | [entries.py](src/entries.py) · [signs.py](src/signs.py) · [exterior_features.py](src/exterior_features.py) |
| LX และหลังคาอาคาร | [lx_exterior.py](src/lx_exterior.py) · [roof_studies.py](src/roof_studies.py) · [aerial_details.py](src/aerial_details.py) · [service_roofs.py](src/service_roofs.py) |
| ต้นไม้ ลาน สนาม และพื้นที่ว่างตามทางเดิน | [site_model.py](src/site_model.py) · [athletics_details.py](src/athletics_details.py) · [site_paths.py](src/site_paths.py) |

## สร้างและตรวจโมเดล

ใช้ Python 3.14 แบบ 64 บิต เปิดเทอร์มินัลที่โฟลเดอร์หลัก

```sh
python -m venv .venv
```

เปิดสภาพแวดล้อมด้วย `.\.venv\Scripts\Activate.ps1` บน PowerShell หรือ `source .venv/bin/activate` บน macOS และ Linux จากนั้นติดตั้งแพ็กเกจ

```sh
python -m pip install --only-binary=:all: -r requirements.txt
python check.py
```

คำสั่งตรวจจะสร้างข้อมูลในหน่วยความจำแล้วเทียบกับไฟล์ที่มีอยู่ รวมถึงตรวจรูปทรงและเครดิตภาพ หลังติดตั้งแพ็กเกจแล้วทำงานแบบออฟไลน์ได้ การเทียบแบบไบต์ต่อไบต์อ้างอิง Windows x64 หากใช้ระบบอื่นให้ดูผลตรวจจาก CI ประกอบ

ถ้าปรับข้อมูลหรือโค้ดแล้ว ให้สร้างไฟล์ใหม่ตามลำดับนี้ คำสั่งสองบรรทัดแรกเขียนทับ GLB และตารางที่สร้างจาก GeoJSON

```sh
python src/build.py
python src/build_detail.py
python check.py
```

ฉบับเว็บใช้ `KHR_mesh_quantization` ค่าต่างของตำแหน่งหลังถอดรหัสต้องไม่เกิน 2 มม. เมื่อเทียบกับฉบับละเอียด เกณฑ์นี้ใช้ตรวจการบีบอัดไฟล์เท่านั้น ความคลาดเคลื่อนจากอาคารจริงยังต้องวัดที่สถานที่จริง

## แก้ข้อความบนป้าย

การแก้ตัวตึกใช้ [ภาพป้ายที่เตรียมไว้](src/sign-atlas.png) ได้เลย ถ้าปรับข้อความ สีตัวหนังสือ สัดส่วนป้าย หรือฟอนต์ ให้สร้างภาพป้ายใหม่ด้วย `python src/signs.py` ก่อนเรียก `python src/build_detail.py` แล้วเก็บทั้ง `sign-atlas.png` และ `sign-atlas.json` ที่สร้างใหม่ไว้ด้วยกัน โปรแกรมจะตรวจลำดับป้าย ตำแหน่งในภาพ ตัวอักษร ฟอนต์ และไฟล์ภาพก่อนฝังลง GLB

เฉพาะขั้นจัดตัวอักษรไทยต้องใช้ Pillow ที่มี RAQM และ FriBidi ลองรัน `python -c "from PIL import features; print(features.check_feature('raqm'))"` ถ้าได้ `False` ให้ตรวจว่ามี FriBidi ที่ตรงกับสถาปัตยกรรมของ Python และระบบมองเห็นไลบรารีนั้น บนเครื่องที่ใช้ทำโมเดลนี้มี `libfribidi-0.dll` จาก MSYS2 UCRT64 ใน PATH

## Blender 4.5 LTS

ถ้าแก้ฉากด้วยมือ ให้เก็บไฟล์งานแยกไว้ก่อน สคริปต์สร้างฉากใหม่จาก GLB โดยไม่อ่านการแก้ไขจากไฟล์ Blender เดิม เปลี่ยน `blender` เป็นพาธของโปรแกรมหากยังไม่ได้ตั้ง PATH

```sh
blender --background --factory-startup --python-exit-code 1 --python blender/render.py -- --model models/kmutt-bangmod-detail.glb --output dist --scene-only
blender --background --disable-autoexec dist/kmutt-bangmod.blend --python-exit-code 1 --python blender/verify_render_scene.py -- --model models/kmutt-bangmod-detail.glb
```

ตรวจฉากที่ส่งมาด้วยได้โดยเปลี่ยน `dist/kmutt-bangmod.blend` ในบรรทัดที่สองเป็น `models/kmutt-bangmod.blend` ถ้าอยากดูการเปลี่ยนแปลงเฉพาะตึก ใช้ชื่อไฟล์ใน [แกลเลอรี](previews/README.md) ตัดนามสกุลออก เช่น

```sh
blender --background --factory-startup --python-exit-code 1 --python blender/render.py -- --model models/kmutt-bangmod-detail.glb --output dist --preview --view bangmod-lx-plaza
```

ค่าเริ่มต้นใช้ CPU ถ้ามีการ์ดที่รองรับ เลือก `--device OPTIX` หรือ `--device CUDA` ได้ ลบ `--preview --view bangmod-lx-plaza` ออกเพื่อเรนเดอร์ครบ 19 มุมและบันทึกฉาก ใช้ [render_elevations.py](blender/render_elevations.py) แทน render.py กับ `--model` และ `--output` เดิมเพื่อสร้างแผ่นรูปด้าน

ถ้าแก้โมเดลละเอียด ให้ตรวจฉากใน `dist/` ก่อน แล้วคัดลอกไฟล์ที่ผ่านการตรวจไปไว้ใน `models/` ก่อนส่งงาน รัน `python check.py --release` เพื่อตรวจว่าฉากตรงกับ GLB และเปิดอ่านภาพเรนเดอร์ได้ครบ

## ก่อนส่ง Pull Request

- ระบุ `featureId` ที่แก้ แล้วแนบภาพก่อนและหลังจากมุมเดียวกัน พร้อมแหล่งอ้างอิงที่ใช้
- แยกสิ่งที่วัดจริง สิ่งที่เห็นในภาพ และสิ่งที่ประมาณให้ชัดเจน
- ถ้าแก้ต้นทาง ให้อัปเดตไฟล์ที่สร้างจากต้นทางนั้นและตรวจด้วย `python check.py` ถ้าแก้เฉพาะ Blender ให้บอกไว้ด้วยว่าแก้จุดไหนและคงไฟล์ต้นฉบับไว้
