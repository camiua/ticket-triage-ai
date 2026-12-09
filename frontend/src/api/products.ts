// Código corto de cada producto de CxLink, como los códigos de aeropuerto.
export const PRODUCT_CODES: Record<string, string> = {
  Archive: 'ARC',
  'Data Lakes': 'DLK',
  Documents: 'DOC',
  Backup: 'BKP',
  ILM: 'ILM',
}

// Orden de los productos en la bandeja (el de config/labels.json).
export const PRODUCTS = Object.keys(PRODUCT_CODES)

export function productCode(product: string): string {
  return PRODUCT_CODES[product] ?? product.slice(0, 3).toUpperCase()
}
