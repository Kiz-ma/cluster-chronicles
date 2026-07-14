import os
import ast
import sys

def get_vagrant_vm_count():
    # Vagrantfile is in the root directory, 2 levels up from app/backend/
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    vagrantfile_path = os.path.join(root_dir, "Vagrantfile")
    
    count = 0
    try:
        with open(vagrantfile_path, "r") as f:
            for line in f:
                # Count lines that define a new VM
                if 'config.vm.define' in line and not line.strip().startswith('#'):
                    count += 1
    except FileNotFoundError:
        print(f"Could not find Vagrantfile at {vagrantfile_path}")
        sys.exit(1)
        
    return count

def get_main_vm_count():
    # Parse main.py to find the VM_CLUSTER array length
    main_path = os.path.join(os.path.dirname(__file__), "main.py")
    
    try:
        with open(main_path, "r") as f:
            # Parse the python file into an Abstract Syntax Tree (AST)
            tree = ast.parse(f.read(), filename="main.py")
            
        # Walk through the code to find the VM_CLUSTER variable
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id == "VM_CLUSTER":
                        if isinstance(node.value, ast.List):
                            return len(node.value.elts)
    except FileNotFoundError:
        print(f"Could not find main.py at {main_path}")
        sys.exit(1)
        
    return 0

if __name__ == "__main__":
    print("Running Custom VM Count Validation Test...")
    
    vagrant_vms = get_vagrant_vm_count()
    main_vms = get_main_vm_count()
    
    print(f" -> Found {vagrant_vms} VMs defined in Vagrantfile")
    print(f" -> Found {main_vms} VMs defined in main.py VM_CLUSTER array")
    
    if vagrant_vms != main_vms:
        print("\n[FAIL] ERROR: VM counts do not match! Did you forget to add a VM to main.py?")
        sys.exit(1) # Exiting with 1 fails the Jenkins pipeline
    
    print("\n[PASS] SUCCESS: VM counts match perfectly!")
    sys.exit(0) # Exiting with 0 passes the pipeline
