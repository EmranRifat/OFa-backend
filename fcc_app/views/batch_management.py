from rest_framework.decorators  import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response    import Response
import datetime

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_all_batch(request):
    """
    Returns the difference in years between the current year and 1959.
    Only authenticated users can access this data.
    The result is provided as a single-element list.
    """
    current_year                = datetime.datetime.now().year # Get the current year
    years_difference            = current_year - 1959  # Calculate years difference
    detailed_year_range_list    = [{"batch_number": i} for i in range(1, years_difference + 1)]  # Create a list of dictionaries

    # Prepare the data to send back
    data = {
        "status"        : "success",
        "status_code"   : 200,  # HTTP Status Code
        "total_batch"   : len(detailed_year_range_list), # Total number of batches
        "data"          : detailed_year_range_list  # List of dictionaries with batch numbers
    }

    # Using DRF's Response object for returning HTTP responses
    return Response(data)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_batch_years(request):
    
    # Extract batch_number from the POST data
    batch_number = request.query_params.get('batch_number', None)

    # Validate that batch_number is provided and is an integer
    if batch_number is None:
        return Response({
            "status"        : "failed",
            "status_code"   : 400,
            "message"       : "Batch number is required."}, status=400)
    
    try:
        batch_number = int(batch_number)
    except ValueError:
        return Response({
            "status"        : "failed",
            "status_code"   : 400,
            "message"       : "Batch number must be an integer."}, status=400)

    # Define hardcoded years for the first 4 batches
    hardcoded_batches = {
        1: {"from_year": 1958, "to_year": 1960},
        2: {"from_year": 1958, "to_year": 1961},
        3: {"from_year": 1958, "to_year": 1962},
        4: {"from_year": 1958, "to_year": 1963},
    }

    # Calculate the year range based on the batch number
    if batch_number in hardcoded_batches:
        year_range = hardcoded_batches[batch_number]
    elif batch_number >= 5:
        from_year = 1960 + batch_number - 7
        to_year = 1960 + batch_number - 1
        year_range = {"from_year": from_year, "to_year": to_year}
    else:
        return Response({
            "status"        : "failed",
            "status_code"   : 400,
            "message"       : "Invalid batch number."}, status=400)

    # Prepare and return the response
    data = {
        "status"            : "success",
        "status_code"       : 200,
        "batch_number"      : batch_number,
        "from_year"         : year_range['from_year'],
        "to_year"           : year_range['to_year']
    }

    return Response(data)