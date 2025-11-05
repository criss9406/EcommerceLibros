import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
import logging

# Configuración de logging básico
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Módulo de Configuración
BASE_URL = 'https://feriachilenadellibro.cl/categoria-producto/economia-y-negocios/'

# URLs adicionales para escalabilidad (múltiples categorías)
CATEGORY_URLS = {
    'economia-y-negocios': 'https://feriachilenadellibro.cl/categoria-producto/economia-y-negocios/',
    'literatura': 'https://feriachilenadellibro.cl/categoria-producto/literatura/',
    'infantil': 'https://feriachilenadellibro.cl/categoria-producto/libros-infantiles/',
    'historia': 'https://feriachilenadellibro.cl/categoria-producto/historia/',
    # Añadir más categorías según necesidad
}

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3'
}

SELECTORS = {
    'product_container': '.products .product',
    'product_name': 'h2.woocommerce-loop-product__title',
    'product_price': 'span.woocommerce-Price-amount',
    'product_category': 'span.ast-woo-product-category, .ast-woo-product-category, .cat-links a, .product-category a, .posted_in a, .category a, .wc-product-category a'
}

# Función de Scraping 
def scrape_prices(url: str, headers: dict, selectors: dict, pages: int = 3, category_name: str = None) -> pd.DataFrame:
    rows = []
    for page in range(1, pages + 1):
        page_url = url if page == 1 else url.rstrip('/') + f'/page/{page}/'
        try:
            response = requests.get(page_url, headers=headers, timeout=20)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')

            products = soup.select(selectors.get('product_container', '.products .product'))

            for product in products:
                # Nombre
                name_el = product.select_one(selectors['product_name'])
                name = name_el.get_text(strip=True) if name_el else None

                # Categoría
                category_el = product.select_one(
                    selectors.get(
                        'product_category',
                        'span.ast-woo-product-category, .ast-woo-product-category, .cat-links a, .product-category a, .posted_in a, .category a, .wc-product-category a'
                    )
                )
                category = category_el.get_text(strip=True) if category_el else None
                #print(category)

                # Precio actual (si hay descuento, está dentro de <ins>)
                current_el = product.select_one('ins .woocommerce-Price-amount, ins bdi')
                if current_el is None:
                    current_el = product.select_one('.price .woocommerce-Price-amount, .price bdi, .woocommerce-Price-amount')

                # Precio original (si hay descuento, está dentro de <del>)
                original_el = product.select_one('del .woocommerce-Price-amount, del bdi')

                current_price_text = current_el.get_text(strip=True) if current_el else None
                original_price_text = original_el.get_text(strip=True) if original_el else None

                rows.append({
                    'Nombre': name,
                    'Precio': current_price_text if current_price_text else original_price_text,
                    'PrecioOriginal': original_price_text,
                    'Pagina': page,
                    'subCategoria': category or category_name,  
                    'CategoriaOrigen': category_name  
                })

            logging.info(f"Página {page}: {len(products)} productos encontrados.")
            time.sleep(random.uniform(1, 3))
        except requests.exceptions.RequestException as e:
            logging.warning(f"Error al scrapear la página {page_url}: {e}")
            continue

    logging.info(f"Scrape completo: {len(rows)} items obtenidos en {pages} páginas.")
    return pd.DataFrame(rows)

# Scraping de múltiples categorías
def scrape_multiple_categories(category_urls: dict, headers: dict, selectors: dict, pages_per_category: int = 3) -> pd.DataFrame:
    """
    Scrapea múltiples categorías y combina los resultados en un solo DataFrame.
    
    Args:
        category_urls: Diccionario con nombre de categoría como clave y URL como valor
        headers: Headers HTTP
        selectors: Selectores CSS
        pages_per_category: Número de páginas a scrapear por categoría
    
    Returns:
        DataFrame combinado con los productos de todas las categorías
    """
    all_dataframes = []
    
    for category_name, url in category_urls.items():
        logging.info(f"Iniciando scraping de categoría: {category_name}")
        try:
            df = scrape_prices(url, headers, selectors, pages=pages_per_category, category_name=category_name)
            if not df.empty:
                all_dataframes.append(df)
                logging.info(f"Categoría '{category_name}': {len(df)} productos extraídos.")
            time.sleep(random.uniform(2, 4))  # Pausa entre categorías
        except Exception as e:
            logging.error(f"Error al scrapear categoría '{category_name}': {e}")
            continue
    
    if all_dataframes:
        combined_df = pd.concat(all_dataframes, ignore_index=True)
        logging.info(f"Total combinado: {len(combined_df)} productos de {len(all_dataframes)} categorías.")
        return combined_df
    else:
        logging.warning("No se obtuvieron datos de ninguna categoría.")
        return pd.DataFrame()

# Función de Procesamiento
def process_data(df: pd.DataFrame, include_insights: bool = True) -> tuple:
    """
    Procesa los datos y calcula métricas separadas.
    
    Args:
        df: DataFrame con datos de scraping
        include_insights: Si True, calcula métricas e insights
    
    Returns:
        Tupla (DataFrame procesado, diccionario de métricas)
    """
    if df.empty:
        return df, {}
    
    # Función auxiliar de limpieza
    def clean_price(series: pd.Series) -> pd.Series: 
        return (
            series.fillna('')
            .str.replace('$', '', regex=False)
            .str.replace(' ', '', regex=False)
            .str.replace('\u00a0', '', regex=False)
            .str.replace('.', '', regex=False)
            .str.replace(',', '.', regex=False)
        )

    df['Precio'] = pd.to_numeric(clean_price(df['Precio']), errors='coerce')
    if 'PrecioOriginal' not in df.columns:
        df['PrecioOriginal'] = None
    df['PrecioOriginal'] = pd.to_numeric(clean_price(df['PrecioOriginal']), errors='coerce')

    # Derivados de descuento (se mantienen en el DataFrame)
    df['TieneDescuento'] = (df['PrecioOriginal'].notna()) & (df['Precio'].notna()) & (df['Precio'] < df['PrecioOriginal'])
    df['DescuentoPct'] = 0.0
    mask = df['TieneDescuento'] & (df['PrecioOriginal'] > 0)
    df.loc[mask, 'DescuentoPct'] = ((df.loc[mask, 'PrecioOriginal'] - df.loc[mask, 'Precio']) / df.loc[mask, 'PrecioOriginal'] * 100).round(2)

    # Diccionario para almacenar métricas
    metrics = {}
    
    if include_insights:
        # Métricas globales
        average_price = df['Precio'].mean()
        if pd.notnull(average_price):
            metrics['precio_promedio_global'] = round(average_price, 2)
            metrics['precio_minimo'] = round(df['Precio'].min(), 2)
            metrics['precio_maximo'] = round(df['Precio'].max(), 2)
            metrics['precio_mediana'] = round(df['Precio'].median(), 2)
            metrics['total_productos'] = len(df)
            metrics['productos_con_descuento'] = int(df['TieneDescuento'].sum())
            
            if metrics['productos_con_descuento'] > 0:
                metrics['descuento_promedio'] = round(df[df['TieneDescuento']]['DescuentoPct'].mean(), 2)
                metrics['descuento_maximo'] = round(df['DescuentoPct'].max(), 2)
            else:
                metrics['descuento_promedio'] = 0.0
                metrics['descuento_maximo'] = 0.0
        else:
            metrics['precio_promedio_global'] = None
            metrics['error'] = "Sin datos suficientes para calcular métricas"
        
        # Métricas por categoría
        if 'CategoriaOrigen' in df.columns and df['CategoriaOrigen'].notna().any():
            category_stats = df.groupby('CategoriaOrigen')['Precio'].agg(['mean', 'count', 'min', 'max']).round(2)
            category_stats.columns = ['PrecioPromedio', 'Cantidad', 'PrecioMin', 'PrecioMax']
            
            # Guardar estadísticas por categoría en el diccionario
            metrics['categorias'] = {}
            for categoria in category_stats.index:
                metrics['categorias'][categoria] = {
                    'precio_promedio': float(category_stats.loc[categoria, 'PrecioPromedio']),
                    'cantidad_productos': int(category_stats.loc[categoria, 'Cantidad']),
                    'precio_minimo': float(category_stats.loc[categoria, 'PrecioMin']),
                    'precio_maximo': float(category_stats.loc[categoria, 'PrecioMax'])
                }
            
            # Tendencias
            metrics['categoria_mas_popular'] = category_stats['Cantidad'].idxmax()
            metrics['categoria_mas_economica'] = category_stats['PrecioPromedio'].idxmin()
            metrics['categoria_mas_cara'] = category_stats['PrecioPromedio'].idxmax()
    
    return df, metrics

# Función de Output
def export_to_csv(df: pd.DataFrame, filename: str = 'precios_libros.csv') -> None:
    df.to_csv(filename, index=False)
    logging.info(f"Data exported to {filename}")

# Función para exportar métricas
def export_metrics(metrics: dict, filename: str = 'metricas.json') -> None:
    """
    Exporta las métricas a un archivo JSON.
    
    Args:
        metrics: Diccionario con las métricas calculadas
        filename: Nombre del archivo de salida
    """
    import json
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(metrics, f, indent=2, ensure_ascii=False)
    logging.info(f"Métricas exportadas a {filename}")

def export_metrics_to_dataframe(metrics: dict) -> pd.DataFrame:
    """
    Convierte las métricas a un DataFrame para facilitar análisis.
    
    Args:
        metrics: Diccionario con las métricas calculadas
    
    Returns:
        DataFrame con las métricas organizadas
    """
    rows = []
    
    # Métricas globales
    if 'precio_promedio_global' in metrics:
        rows.append({
            'Tipo': 'Global',
            'Metrica': 'Precio Promedio',
            'Valor': metrics.get('precio_promedio_global'),
            'Categoria': None
        })
        rows.append({
            'Tipo': 'Global',
            'Metrica': 'Precio Mínimo',
            'Valor': metrics.get('precio_minimo'),
            'Categoria': None
        })
        rows.append({
            'Tipo': 'Global',
            'Metrica': 'Precio Máximo',
            'Valor': metrics.get('precio_maximo'),
            'Categoria': None
        })
        rows.append({
            'Tipo': 'Global',
            'Metrica': 'Total Productos',
            'Valor': metrics.get('total_productos'),
            'Categoria': None
        })
        rows.append({
            'Tipo': 'Global',
            'Metrica': 'Productos con Descuento',
            'Valor': metrics.get('productos_con_descuento'),
            'Categoria': None
        })
    
    # Métricas por categoría
    if 'categorias' in metrics:
        for categoria, stats in metrics['categorias'].items():
            rows.append({
                'Tipo': 'Por Categoría',
                'Metrica': 'Precio Promedio',
                'Valor': stats['precio_promedio'],
                'Categoria': categoria
            })
            rows.append({
                'Tipo': 'Por Categoría',
                'Metrica': 'Cantidad Productos',
                'Valor': stats['cantidad_productos'],
                'Categoria': categoria
            })
    
    return pd.DataFrame(rows)

# Main
if __name__ == '__main__':
    
    import argparse
    
    parser = argparse.ArgumentParser(description='Scraper de Feria Chilena del Libro')
    parser.add_argument('--mode', choices=['single', 'multiple'], default='single',
                        help='Modo: single (una categoría) o multiple (múltiples categorías)')
    parser.add_argument('--category', type=str, default='economia-y-negocios',
                        help='Nombre de categoría para modo single')
    parser.add_argument('--pages', type=int, default=3,
                        help='Número de páginas a scrapear por categoría')
    parser.add_argument('--output', type=str, default='precios_libros.csv',
                        help='Nombre del archivo CSV de salida')
    
    args = parser.parse_args()
    
    time.sleep(random.uniform(1, 5))  # Pausa ética inicial
    
    if args.mode == 'multiple':
        # Modo escalado: múltiples categorías
        logging.info("Modo MULTIPLE: Scraping de múltiples categorías")
        df = scrape_multiple_categories(CATEGORY_URLS, HEADERS, SELECTORS, pages_per_category=args.pages)
    else:
        # Modo simple: una categoría
        logging.info(f"Modo SINGLE: Scraping de categoría '{args.category}'")
        url = CATEGORY_URLS.get(args.category, BASE_URL)
        df = scrape_prices(url, HEADERS, SELECTORS, pages=args.pages, category_name=args.category)
    
    if not df.empty:
        df, metrics = process_data(df, include_insights=True)
        
        # Exportar datos principales
        export_to_csv(df, args.output)
        logging.info(f"Proceso completado. {len(df)} productos exportados a {args.output}")
        
        # Exportar métricas
        if metrics:
            # Exportar como JSON
            metrics_json_file = args.output.replace('.csv', '_metricas.json')
            export_metrics(metrics, metrics_json_file)
            
            # Exportar como DataFrame/CSV
            metrics_df = export_metrics_to_dataframe(metrics)
            metrics_csv_file = args.output.replace('.csv', '_metricas.csv')
            export_to_csv(metrics_df, metrics_csv_file)
            
            # Mostrar resumen en consola
            logging.info("\n" + "="*60)
            logging.info("RESUMEN DE MÉTRICAS:")
            logging.info("="*60)
            if 'precio_promedio_global' in metrics:
                logging.info(f"Precio promedio global: ${metrics['precio_promedio_global']:,.0f}")
                logging.info(f"Total productos: {metrics['total_productos']}")
                logging.info(f"Productos con descuento: {metrics['productos_con_descuento']}")
            if 'categoria_mas_popular' in metrics:
                logging.info(f"Categoría más popular: {metrics['categoria_mas_popular']}")
                logging.info(f"Categoría más económica: {metrics['categoria_mas_economica']}")
            logging.info("="*60 + "\n")
    else:
        logging.error("No se obtuvieron datos. Revisa la configuración y los selectores.")

