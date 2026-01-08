from qgis.core import *
import numpy as np


def calculate_raster_area(raster_layer, pixel_resolution_arcsec=1, latitude=None):

    provider = raster_layer.dataProvider()
    band = 1  
    extent = raster_layer.extent()
    if latitude is None:
        crs = raster_layer.crs()
        if crs.isGeographic():
            latitude = (extent.yMaximum() + extent.yMinimum()) / 2
        else:
            print("⚠ CRS не географический, используется приблизительная площадь пикселя")
            latitude = 45  

    # Константы
    EARTH_RADIUS_M = 6371008.8  
    DEGREE_TO_RAD = np.pi / 180
    ARC_SEC_TO_DEG = 1 / 3600 
    pixel_size_deg = pixel_resolution_arcsec * ARC_SEC_TO_DEG
    lat_rad = latitude * DEGREE_TO_RAD
    pixel_size_m_east = EARTH_RADIUS_M * np.cos(lat_rad) * pixel_size_deg * DEGREE_TO_RAD
    pixel_size_m_north = EARTH_RADIUS_M * pixel_size_deg * DEGREE_TO_RAD
    # Площадь пикселя в квадратных метрах
    pixel_area_sq_m = abs(pixel_size_m_east * pixel_size_m_north)
    pixel_area_hectares = pixel_area_sq_m / 10000  # 1 га = 10 000 м²
    block = provider.block(band, provider.extent(),
                           provider.xSize(), provider.ySize())
    data = np.array(block.data(), dtype=np.uint8)
    unique_values = np.unique(data)

    # Рассчитываем площадь 
    results = {}
    for value in unique_values:
       
        if value != 0 and value != 255:  
            count = np.sum(data == value)
            area_sq_m = count * pixel_area_sq_m
            area_hectares = area_sq_m / 10000
            results[value] = {
                'count': int(count),
                'area_sq_m': area_sq_m,
                'area_hectares': area_hectares
            }

    return results, pixel_area_sq_m, pixel_area_hectares, latitude


RASTER_LAYER_NAME = "MH"  # <-- БУ МАНЫ

raster_layer = None
for layer in QgsProject.instance().mapLayers().values():
    if layer.name() == RASTER_LAYER_NAME and layer.type() == QgsMapLayerType.RasterLayer:
        raster_layer = layer
        break

if raster_layer:
    print("=" * 70)
    print(f"РАСЧЕТ ПЛОЩАДИ РАСТРА: {RASTER_LAYER_NAME}")
    print("=" * 70)

    # Проверяем CRS
    crs = raster_layer.crs()
    print(f"CRS: {crs.authid()} - {crs.description()}")

    if crs.isGeographic():
        print("✓ CRS является географическим (широта/долгота)")
    else:
        print("⚠ CRS не географический, расчет площади может быть приблизительным")

    # Получаем экстент для определения средней широты
    extent = raster_layer.extent()
    print(f"Экстент растра:")
    print(f"  Xmin: {extent.xMinimum():.6f}, Xmax: {extent.xMaximum():.6f}")
    print(f"  Ymin: {extent.yMinimum():.6f}, Ymax: {extent.yMaximum():.6f}")

    # Анализируем данные растра
    provider = raster_layer.dataProvider()
    print(f"\nХарактеристики растра:")
    print(f"  Ширина x Высота: {raster_layer.width()} x {raster_layer.height()}")
    print(f"  Всего пикселей: {raster_layer.width() * raster_layer.height():,}")

    # Определяем данные о пикселях
    data_type = provider.dataType(1)
    data_type_names = {
        1: "Byte (8-bit)",
        2: "UInt16",
        3: "Int16",
        4: "UInt32",
        5: "Int32",
        6: "Float32",
        7: "Float64"
    }
    print(f"  Тип данных: {data_type_names.get(data_type, 'Unknown')}")

    # Рассчет площади
    print(f"\nРасчет площади:")
    print(f"  Предполагаемое разрешение: 1 угловая секунда на пиксель")

    results, pixel_area, pixel_area_hectares, used_latitude = calculate_raster_area(raster_layer)

    print(f"  Используемая широта для расчета: {used_latitude:.2f}°")
    print(f"  Расчетная площадь пикселя: {pixel_area:.2f} кв.м ({pixel_area_hectares:.6f} га)")
    print(f"  На экваторе: ~30.87 м x 30.87 м = ~953 кв.м")
    print(f"  На широте {used_latitude:.1f}°: ~{np.sqrt(pixel_area):.1f} м x ~{np.sqrt(pixel_area):.1f} м")

    print("-" * 70)

    total_pixels = 0
    total_area_hectares = 0
    total_area_sq_m = 0

    # Сортируем
    sorted_results = dict(sorted(results.items()))

    for value, stats in sorted_results.items():
        print(f"Класс {value}:")
        print(f"  • Количество пикселей: {stats['count']:,}")
        print(f"  • Площадь: {stats['area_sq_m']:,.2f} кв.м")
        print(f"  • Площадь: {stats['area_hectares']:,.4f} га")

        
        if total_pixels > 0:
            percentage = (stats['count'] / total_pixels) * 100
            print(f"  • Процент от общей площади: {percentage:.2f}%")
        print("-" * 40)

        total_pixels += stats['count']
        total_area_hectares += stats['area_hectares']
        total_area_sq_m += stats['area_sq_m']

    print("=" * 70)
    print("СУММАРНАЯ СТАТИСТИКА:")
    print(f"Всего классов: {len(results)}")
    print(f"Всего пикселей с данными: {total_pixels:,}")
    print(f"Общая площадь: {total_area_sq_m:,.2f} кв.м")
    print(f"Общая площадь: {total_area_hectares:,.4f} га")

    total_raster_pixels = raster_layer.width() * raster_layer.height()
    nodata_pixels = total_raster_pixels - total_pixels
    print(f"\nОбщее количество пикселей в растре: {total_raster_pixels:,}")
    print(f"Пикселей с данными (классы 1-254): {total_pixels:,}")
    print(f"Пикселей NoData (возможно 0 и 255): {nodata_pixels:,}")

    if total_raster_pixels > 0:
        coverage_percentage = (total_pixels / total_raster_pixels) * 100
        print(f"Процент покрытия данными: {coverage_percentage:.2f}%")

    print("=" * 70)

    # Экспорт
    export_to_file = input("\nЭкспортировать результаты в CSV файл? (y/n): ")
    if export_to_file.lower() == 'y':
        import csv
        from datetime import datetime

        filename = f"raster_areas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['class', 'pixel_count', 'area_sq_m', 'area_hectares', 'percentage']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

            writer.writeheader()
            for value, stats in sorted_results.items():
                percentage = (stats['count'] / total_pixels * 100) if total_pixels > 0 else 0
                writer.writerow({
                    'class': value,
                    'pixel_count': stats['count'],
                    'area_sq_m': f"{stats['area_sq_m']:.2f}",
                    'area_hectares': f"{stats['area_hectares']:.4f}",
                    'percentage': f"{percentage:.2f}"
                })

         
            writer.writerow({})
            writer.writerow({
                'class': 'TOTAL',
                'pixel_count': total_pixels,
                'area_sq_m': f"{total_area_sq_m:.2f}",
                'area_hectares': f"{total_area_hectares:.4f}",
                'percentage': "100.00"
            })

          
            writer.writerow({})
            writer.writerow(
                {'class': 'METADATA', 'pixel_count': '', 'area_sq_m': '', 'area_hectares': '', 'percentage': ''})
            writer.writerow(
                {'class': 'Raster name', 'pixel_count': RASTER_LAYER_NAME, 'area_sq_m': '', 'area_hectares': '',
                 'percentage': ''})
            writer.writerow(
                {'class': 'Pixel resolution', 'pixel_count': '1 arc-second', 'area_sq_m': '', 'area_hectares': '',
                 'percentage': ''})
            writer.writerow(
                {'class': 'Pixel area at equator', 'pixel_count': '~953 sq.m', 'area_sq_m': '', 'area_hectares': '',
                 'percentage': ''})
            writer.writerow({'class': 'Pixel area at used latitude', 'pixel_count': f'{used_latitude:.2f}°',
                             'area_sq_m': f'{pixel_area:.2f} sq.m', 'area_hectares': '', 'percentage': ''})

        print(f"✓ Результаты сохранены в файл: {filename}")

else:
    print("=" * 60)
    print("СЛОЙ НЕ НАЙДЕН!")
    print("=" * 60)
    print(f"Слой с именем '{RASTER_LAYER_NAME}' не найден среди растровых слоев.")

    print("\nДоступные растровые слои:")
    print("-" * 40)

    raster_layers = []
    for layer_id, layer in QgsProject.instance().mapLayers().items():
        if layer.type() == QgsMapLayerType.RasterLayer:
            raster_layers.append(layer.name())

    if raster_layers:
        for i, name in enumerate(raster_layers, 1):
            print(f"{i}. {name}")
    else:
        print("Нет загруженных растровых слоев")

    print("\nИНСТРУКЦИЯ:")
    print("1. Загрузите растровый слой в QGIS")
    print("2. Посмотрите его название в панели 'Слои'")
    print(f"3. Вставьте название в переменную RASTER_LAYER_NAME")
    print("4. Запустите скрипт повторно")
    print("=" * 60)