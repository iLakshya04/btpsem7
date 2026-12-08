import re
import csv
import sys
from collections import namedtuple

# Define the structure for the output data, including a label for the value type
# This is an internal structure used before combining Mag and Phase
DataPoint = namedtuple('DataPoint', ['X', 'h', 'Frequency', 'S21_Value', 'S21_Type'])

def process_file(filepath, const_param_name, const_param_value):
    """
    Parses a single text file, assuming it varies one parameter (X or h) 
    and keeps the other constant.
    
    Args:
        filepath (str): Path to the input data file.
        const_param_name (str): The parameter that is constant across the file ('X' or 'h').
        const_param_value (float): The value of the constant parameter.
    
    Returns:
        list[DataPoint]: A list of structured data points.
    """
    
    print(f"--- Processing: {filepath} (Constant {const_param_name} = {const_param_value}) ---")
    
    # Regex to capture the varying parameter from the header line, e.g., (x=2) or (h=4)
    # It captures the parameter name (group 1) and its value (group 2).
    # It also captures the S21 type (abs or arg) from the end (group 4).
    # Example header: SZmin(1),Zmax(1) (x=2)/abs,dB
    header_pattern = re.compile(r'\((x|h)=(\d+(\.\d*)?)\)/(abs|arg)', re.IGNORECASE)
    
    # Stores the currently varying parameter value (e.g., current X if const_param_name is 'h')
    current_var_value = None
    current_s21_type = None
    all_data = []

    try:
        with open(filepath, 'r') as infile:
            for i, line in enumerate(infile):
                line = line.strip()
                if not line or '---' in line: # Skip blank lines and separator lines
                    continue

                # 1. Check for a new parameter block header
                match = header_pattern.search(line)
                if match:
                    # Found a new header, update the varying parameter
                    var_name = match.group(1).upper() # 'X' or 'H'
                    var_value = float(match.group(2)) # The value (e.g., 2.0)
                    current_s21_type = match.group(4).lower() # 'abs' or 'arg'
                    
                    # We are confident the header gives us the variable value (current_var_value)
                    # and the S21 type.
                    current_var_value = var_value
                    
                    print(f"  > New block found: {var_name}={var_value}. S21 Type: {current_s21_type}")
                    continue
                
                # 2. Check for numerical data (Frequency vs S21)
                # Data is assumed to be two columns of space-separated floats
                try:
                    # Use split() which handles varying amounts of whitespace
                    parts = line.split() 
                    if len(parts) == 2:
                        freq = float(parts[0])
                        s21 = float(parts[1])

                        # Map the current values to X and h based on the constant parameter
                        if const_param_name == 'h':
                            X = current_var_value
                            h = const_param_value
                        else: # const_param_name == 'X'
                            X = const_param_value
                            h = current_var_value
                        
                        # Only append if we have a valid parameter context
                        if current_var_value is not None and current_s21_type is not None:
                            all_data.append(DataPoint(X, h, freq, s21, current_s21_type))
                        else:
                            # This usually happens when parsing the initial non-data header lines
                            pass 

                except ValueError:
                    # Line was neither a header nor valid numerical data
                    pass 
                except Exception as e:
                    print(f"  > Error parsing data line {i+1} in {filepath}: {e}")

    except Exception as e:
        print(f"An error occurred while opening or reading {filepath}: {e}")
        # In a real-world scenario, you might return all_data collected up to this point,
        # but for simplicity, we let the execution continue.
        
    print(f"--- Finished processing {filepath}. Found {len(all_data)} data points. ---")
    return all_data


def write_consolidated_csv(all_data, output_filepath):
    """Writes the combined data (mag and phase) to a single structured CSV."""

    if not all_data:
        print("\nNo structured data was parsed from any file.")
        return

    # Use a dictionary to group magnitude and phase data by a unique key: (X, h, Frequency)
    combined_data = {}

    for dp in all_data:
        # Create the unique key for grouping
        key = (dp.X, dp.h, dp.Frequency)
        if key not in combined_data:
            # Initialize with placeholders
            combined_data[key] = {'X': dp.X, 'h': dp.h, 'Frequency': dp.Frequency, 'S21_Mag': None, 'S21_Phase': None}
        
        # Assign the value based on its type
        if dp.S21_Type == 'abs':
            combined_data[key]['S21_Mag'] = dp.S21_Value
        elif dp.S21_Type == 'arg':
            combined_data[key]['S21_Phase'] = dp.S21_Value
        
    
    try:
        with open(output_filepath, 'w', newline='') as outfile:
            # Updated field names to include units as requested
            fieldnames = ['X (um)', 'h (um)', 'Frequency (THz)', 'S21_Mag (dB)', 'S21_Phase (degrees)']
            writer = csv.DictWriter(outfile, fieldnames=fieldnames)
            
            # Write the header row
            writer.writeheader()
            
            # Write all data rows (sorted for cleaner output)
            sorted_keys = sorted(combined_data.keys())
            for key in sorted_keys:
                # We map the dictionary values to the required fieldnames
                row = {
                    'X (um)': combined_data[key]['X'],
                    'h (um)': combined_data[key]['h'],
                    'Frequency (THz)': combined_data[key]['Frequency'],
                    'S21_Mag (dB)': combined_data[key]['S21_Mag'],
                    'S21_Phase (degrees)': combined_data[key]['S21_Phase']
                }
                writer.writerow(row)

        print(f"\n✅ Successfully created CONSOLIDATED CSV file: {output_filepath}")
        print(f"Total unique (X, h, Frequency) combinations written: {len(combined_data)}")

    except Exception as e:
        print(f"\nAn error occurred during CSV writing: {e}")


if __name__ == '__main__':
    # ----------------------------------------------------------------------
    # --- CRITICAL CONFIGURATION: CONSTANT VALUES (UPDATED PER USER) ---
    # ----------------------------------------------------------------------
    
    # When X is varied, h is constant at 0.5 um
    H_CONST_FOR_X_VAR = 0.5  
    
    # When h is varied, X is constant at 63 um
    X_CONST_FOR_H_VAR = 63.0  
    
    # List of files and their configuration
    file_configs = [
        # X is the varying parameter (h is constant at 0.5)
        {'filepath': '65_sqr_s21_xvar_mag.txt', 'const_param_name': 'h', 'const_param_value': H_CONST_FOR_X_VAR},
        {'filepath': '65_sqr_s21_xvar_phase.txt', 'const_param_name': 'h', 'const_param_value': H_CONST_FOR_X_VAR},
        
        # h is the varying parameter (X is constant at 63.0) - MAGNITUDE
        {'filepath': '65_sqr_s21_hvar_mag.txt', 'const_param_name': 'X', 'const_param_value': X_CONST_FOR_H_VAR},
        
        # h is the varying parameter (X is constant at 63.0) - PHASE (NEWLY INCLUDED)
        {'filepath': '65_sqr_s21_hvar_phase.txt', 'const_param_name': 'X', 'const_param_value': X_CONST_FOR_H_VAR},
    ]

    OUTPUT_FILE = 'consolidated_s21_data.csv'

    # ----------------------------------------------------------------------
    # --- MAIN EXECUTION ---
    # ----------------------------------------------------------------------
    
    all_combined_data = []

    # 1. Process all files sequentially
    for config in file_configs:
        parsed_data = process_file(
            config['filepath'], 
            config['const_param_name'], 
            config['const_param_value']
        )
        all_combined_data.extend(parsed_data)

    # 2. Consolidate Mag and Phase and write the final CSV
    write_consolidated_csv(all_combined_data, OUTPUT_FILE)
