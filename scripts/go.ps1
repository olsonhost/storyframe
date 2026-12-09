cmd /c del thumb_temp\vermont*.*
python scripts/mp4_to_img.py https://atomicflix.sfo3.cdn.digitaloceanspaces.com/vermont/Vermont%20Ep1.mp4 -n 2 -s 0 -r --output-dir thumb_temp -f vermont
python scripts/mp4_to_img.py https://atomicflix.sfo3.cdn.digitaloceanspaces.com/vermont/Vermont%20Ep2.mp4 -n 1 -s 0 -r --output-dir thumb_temp -f vermont
python scripts/mp4_to_img.py https://atomicflix.sfo3.cdn.digitaloceanspaces.com/vermont/Vermont%20Ep3.mp4 -n 1 -s 0 -r --output-dir thumb_temp -f vermont
python scripts/mp4_to_img.py https://atomicflix.sfo3.cdn.digitaloceanspaces.com/vermont/Vermont%20Ep4.mp4 -n 1 -s 0 -r --output-dir thumb_temp -f vermont
python scripts/mp4_to_img.py https://atomicflix.sfo3.cdn.digitaloceanspaces.com/vermont/Vermont%20Ep5.mp4 -n 1 -s 0 -r --output-dir thumb_temp -f vermont
python scripts/mp4_to_img.py https://atomicflix.sfo3.cdn.digitaloceanspaces.com/vermont/Vermont%20Ep6.mp4 -n 1 -s 0 -r --output-dir thumb_temp -f vermont
python scripts/mp4_to_img.py https://atomicflix.sfo3.cdn.digitaloceanspaces.com/vermont/Vermont%20Ep7.mp4 -n 1 -s 0 -r --output-dir thumb_temp -f vermont

python scripts/gen.py --source thumb_temp/vermont.jpg --target vermont/cover.jpg
python scripts/gen.py --source thumb_temp/vermont1.jpg --target vermont/vermont1.jpg
python scripts/gen.py --source thumb_temp/vermont2.jpg --target vermont/vermont2.jpg
python scripts/gen.py --source thumb_temp/vermont3.jpg --target vermont/vermont3.jpg
python scripts/gen.py --source thumb_temp/vermont4.jpg --target vermont/vermont4.jpg
python scripts/gen.py --source thumb_temp/vermont5.jpg --target vermont/vermont5.jpg
python scripts/gen.py --source thumb_temp/vermont6.jpg --target vermont/vermont6.jpg
python scripts/gen.py --source thumb_temp/vermont7.jpg --target vermont/vermont7.jpg
