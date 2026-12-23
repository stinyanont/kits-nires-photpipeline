import os, glob, copy, argparse

import numpy as np

from astropy.io import fits
from astropy.wcs import WCS

#We will divide by zero. Shoot me.
np.seterr(divide='ignore')

def fix_NIRES_WCS(header, verbose = False):
    """
    Fix NIRES SVC WCS header. The WCS header provided with NIRES SVC data
    does NOT take the PA into account and has a wrong reference pixel.
    
    We fix this by rotating the CD matrix by 180 - PA degrees.

    We also found that the CRPIX provided does not change with the pointing origin.
    We fix this by seting CRPIX corresponding to the selected pointing origin.
    
    TO DO: find a way to translate the PO provided to the pixel coordinates
    Right now, just use the measured position in our data

    Input: original header
    Output: FITS header with the CD matrix fixed
    """
    PA = header['ROTDEST'] #PA of vertical axis of the image
    #load up the original CD
    original_CD = np.array([[header['CD1_1'], header['CD1_2']],
                            [header['CD2_1'], header['CD2_2']]])
    theta = np.radians(180 - PA)
    rotation_matrix = np.array( [[np.cos(theta), -np.sin(theta)],\
                                 [np.sin(theta),  np.cos(theta)]])
    #rotate the CD matrix
    new_CD = np.matmul(rotation_matrix, original_CD)

    header['CD1_1'] = new_CD[0,0]
    header['CD1_2'] = new_CD[0,1]
    header['CD2_1'] = new_CD[1,0]
    header['CD2_2'] = new_CD[1,1]

    #Also reset CRPIX
    ####Right now just use measured value from data. 
    ####Figure out how to get this from the pointing origin specified in mm
    if verbose: print('PA = %d, PO is %s'%(PA, header['PONAME']))

    #Trying to figure out XYPIX from the published offsets in mm. Failed. 
    # pix = 18.5 #micron
    # refpix    = np.array([512,512])
    # REF       = np.array([ 0.1674, -0.0071])
    # NIRES     = np.array([ 0.00065, 0.0016])
    # SLIT_IMAG = np.array([-0.0069, 0.0016])
    # REFSLIT   = np.array([0.00175, 0.00077])
    # IMAG      = np.array([-0.0357, 0.00146 ])
    # MIRA      = np.array([-0.02116, 0.02273 ])

    # cr_dict = { 'REF':      refpix + REF      /(pix*10**-6),
    #             'NIRES':    refpix + NIRES    /(pix*10**-6),
    #             'SLIT_IMAG':refpix + SLIT_IMAG/(pix*10**-6),
    #             'REFSLIT':  refpix + REFSLIT  /(pix*10**-6),
    #             'IMAG':     refpix + IMAG     /(pix*10**-6),
    #             'MIRA':     refpix + MIRA    /(pix*10**-6)}
    # print(cr_dict)


    if 'IMAG' in header['PONAME']:
        # print('IMAG PO')
        header['CRPIX1'] = 482.4
        header['CRPIX2'] = 454.5
        if verbose:
            print('PA = %d, PO is %s'%(PA, header['PONAME']))
    elif 'NIRES' in header['PONAME']:
        # print("NIRES PO")
        header['CRPIX1'] = 84.28
        header['CRPIX2'] = 450.16
        if verbose:
            print('PA = %d, PO is %s'%(PA, header['PONAME']))  
    elif 'Slit_imag' in header['PONAME']:
        header['CRPIX1'] = 172.0
        header['CRPIX2'] = 473.0
        if verbose:
            print('PA = %d, PO is %s'%(PA, header['PONAME'])) 
    else:
        print("Trouble")
    # print("TEST")
    # print(header['CRPIX1'], header['CRPIX2'])
    return header


def fixWCS(path, suffix = 'fixedWCS'):
    """
    Fix WCS of all NIRES SVC image files in the path
    The code does not check for you if these are NIRES
    SVC files, so only run on NIRES data, otherwise everything 
    gets "fixed"
    """
    files = glob.glob(path+'/v*.fits*')
    for file in files:
        out_name = file.split('.fits')[0]+'.%s.fits'%suffix
        if file[-3:] == '.gz':
            out_name = out_name +'.gz'
    #     print(out_name)
        hdu = fits.open(file)
        new_header = fix_NIRES_WCS(hdu[0].header)
        hdu[0].header = new_header 
        # hdul = fits.HDUList([hdu])
        hdu.writeto(out_name, overwrite=True)

def fixWCSfile(file, suffix = 'fixedWCS', keep_zip = False, verbose = False):
    """
    Same as the above, but for specified files. 
    """
    out_name = file.split('.fits')[0]+'.%s.fits'%suffix
    if keep_zip:
        #Keep .gz files zipped. This is significantly slower
        if file[-3:] == '.gz':
            out_name = out_name +'.gz'
    # print(out_name)
    hdu = fits.open(file)
    new_header = fix_NIRES_WCS(hdu[0].header, verbose = verbose)
    hdu[0].header = new_header 
    # hdul = fits.HDUList([hdu])
    hdu.writeto(out_name, overwrite=True) 

if __name__ == '__main__': 
    #Arguments parser
    parser = argparse.ArgumentParser(
                        prog='Fix_NIRES_WCS',
                        description='Fix NIRES Slit Viewing Camera WCS.',
                        epilog='python Fix_NIRES_WCS.py filenames')
    parser.add_argument('filenames')
    parser.add_argument('-v', '--verbose', default = False, action = 'store_true')
    parser.add_argument('-z', '--zip', default = False, action = 'store_true')
    parser.add_argument('--suffix', default = 'fixedWCS')

    args = parser.parse_args()

    files = glob.glob(args.filenames)
    files.sort()
    for file in files:
        # print(args.suffix)
        if args.verbose: 
            print("Processing %s"%file)
        fixWCSfile(file, suffix = args.suffix, keep_zip = args.zip, verbose = args.verbose)